import asyncio, json, os, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import edge_tts
from playwright.async_api import async_playwright

ROOT = Path(__file__).parent
OUT = ROOT / "output"
ASSETS = OUT / "screens"
AUDIO = OUT / "audio"
for p in (OUT, ASSETS, AUDIO): p.mkdir(parents=True, exist_ok=True)
CFG = json.loads((ROOT / "video.json").read_text())
W,H = CFG.get("resolution",[1920,1080])
VOICE = os.getenv("TTS_VOICE", CFG.get("voice","en-AU-WilliamNeural"))
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
def font(size,bold=False):
    name="DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    p=Path(FONT_DIR)/name
    return ImageFont.truetype(str(p),size) if p.exists() else ImageFont.load_default()
def wrap(draw, text, f, maxw):
    words=text.split(); lines=[]; line=""
    for word in words:
        trial=(line+" "+word).strip()
        if draw.textbbox((0,0),trial,font=f)[2] <= maxw: line=trial
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    return lines
def overlay(src, title, subtitle, bullets, idx, total, url=None):
    im=Image.open(src).convert("RGB").resize((W,H))
    # dark lower-third, preserving the actual page screenshot above
    band=Image.new("RGBA",(W,390),(5,12,27,235)); im=im.convert("RGBA")
    im.alpha_composite(band,(0,H-390))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((70,H-350,360,H-300),radius=18,fill=(19,151,143,255))
    d.text((92,H-342),"EARNING ONLINE KE",font=font(24,True),fill="white")
    d.text((70,H-275),title,font=font(48,True),fill=(255,214,75))
    y=H-205
    for line in wrap(d,subtitle,font(27),W-150)[:2]:
        d.text((75,y),line,font=font(27),fill="white"); y+=38
    y+=8
    for b in bullets[:3]:
        d.ellipse((78,y+10,92,y+24),fill=(30,205,170))
        lines=wrap(d,b,font(24),W-190)
        for line in lines[:1]:
            d.text((112,y),line,font=font(24),fill=(235,241,248))
        y+=34
    if url:
        d.text((75,H-52),url[:110],font=font(19),fill=(157,205,255))
    d.text((W-175,H-52),f"{idx:02d} / {total:02d}",font=font(20,True),fill="white")
    return im.convert("RGB")
async def capture_pages(items):
    async with async_playwright() as p:
        browser=await p.chromium.launch()
        page=await browser.new_page(viewport={"width":W,"height":H},device_scale_factor=1)
        for item in items:
            dest=ASSETS/(item["id"]+".jpg")
            ok=False; errors=[]
            for url in [item.get("url"),item.get("fallback_url")]:
                if not url: continue
                try:
                    await page.goto(url,wait_until="domcontentloaded",timeout=45000)
                    await page.wait_for_timeout(2500)
                    await page.screenshot(path=str(dest),full_page=False,quality=88,type="jpeg")
                    ok=True; item["captured_url"]=url; break
                except Exception as e: errors.append(str(e)[:220])
            if not ok:
                # No fabricated site UI: use a branded neutral fallback with a clear unavailable notice.
                im=Image.new("RGB",(W,H),(12,22,42)); d=ImageDraw.Draw(im)
                d.text((100,180),"OFFICIAL WEBSITE COULD NOT BE CAPTURED",font=font(46,True),fill=(255,214,75))
                d.text((100,280),item["name"],font=font(60,True),fill="white")
                d.text((100,390),item.get("url",""),font=font(30),fill=(150,210,255))
                d.text((100,500),"Check the official link directly. This slide does not imitate the website.",font=font(28),fill="white")
                im.save(dest,quality=88)
                item["capture_warning"]="Screenshot unavailable: "+" | ".join(errors)
        await browser.close()
def run(cmd):
    subprocess.run(cmd,check=True)
async def main():
    all_items=CFG["slides"]+CFG["sites"]+CFG["closing"]
    await capture_pages(CFG["sites"])
    manifest=[]; srt=[]; offset=0.0
    # Create one narration audio segment per slide, using actual written script.
    for i,item in enumerate(all_items,1):
        audio=AUDIO/f"{i:02d}.mp3"
        try:
            communicate=edge_tts.Communicate(item["narration"],VOICE,rate="-3%",volume="+0%")
            await communicate.save(str(audio))
        except Exception:
            if VOICE != "en-GB-RyanNeural":
                communicate=edge_tts.Communicate(item["narration"],"en-GB-RyanNeural",rate="-3%")
                await communicate.save(str(audio))
            else: raise
        # Read actual audio duration.
        probe=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(audio)],text=True)
        duration=float(probe.strip())+0.5
        if item in CFG["sites"]:
            idx=CFG["sites"].index(item)+1
            title=f"{idx}. {item['name']}"
            subtitle=item["tagline"]
            bullets=item["bullets"]
            src=ASSETS/(item["id"]+".jpg")
            url=item.get("captured_url",item["url"])
        else:
            title=item["title"]; subtitle=item["subtitle"]; bullets=item["bullets"]
            src=OUT/"titlecard.jpg"
            if not src.exists():
                Image.new("RGB",(W,H),(10,20,40)).save(src)
            url=None
        frame=OUT/f"frame_{i:02d}.jpg"
        overlay(src,title,subtitle,bullets,i,len(all_items),url).save(frame,quality=92)
        manifest.append((frame,duration,audio))
        start=offset; end=offset+duration
        def ts(t):
            ms=int(round(t*1000)); h=ms//3600000; ms%=3600000; m=ms//60000; ms%=60000; s=ms//1000; ms%=1000
            return f"{h:02}:{m:02}:{s:02},{ms:03}"
        caption=item["narration"]
        srt.append(f"{i}\n{ts(start)} --> {ts(end)}\n{caption}\n")
        offset=end
    (OUT/"video.srt").write_text("\n".join(srt),encoding="utf-8")
    # Build a concat timeline with a matching audio track for every slide.
    concat=OUT/"timeline.txt"
    lines=[]
    for frame,dur,audio in manifest:
        lines += [f"file '{frame.resolve()}'",f"duration {dur:.3f}"]
    lines.append(f"file '{manifest[-1][0].resolve()}'")
    concat.write_text("\n".join(lines)+"\n")
    audios=[]
    for _,_,a in manifest: audios += ["-i",str(a)]
    inputs="".join([f"[{i+1}:a]" for i in range(len(manifest))])
    filtergraph=f"{inputs}concat=n={len(manifest)}:v=0:a=1[aout]"
    cmd=["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),*audios,"-filter_complex",filtergraph,"-map","0:v:0","-map","[aout]","-r",str(CFG.get("fps",30)),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",str(OUT/"earning-online-ke-2026.mp4")]
    run(cmd)
    # Thumbnail from the actual intro frame.
    Image.open(manifest[0][0]).resize((1280,720)).save(OUT/"thumbnail.jpg",quality=90)
    (OUT/"manifest.json").write_text(json.dumps({"voice":VOICE,"duration_seconds":offset,"slides":len(manifest),"screenshots":[{k:v for k,v in x.items() if k in ("id","name","captured_url","capture_warning")} for x in CFG["sites"]]},indent=2))
    print(json.dumps({"video":str(OUT/"earning-online-ke-2026.mp4"),"thumbnail":str(OUT/"thumbnail.jpg"),"captions":str(OUT/"video.srt"),"duration_seconds":offset,"slides":len(manifest),"voice":VOICE}))
if __name__=="__main__": asyncio.run(main())
