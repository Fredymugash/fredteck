import asyncio, json, os, re, subprocess, sys
from datetime import datetime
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

def make_visual_card(item, idx):
    # Branded visual for non-website slides: navy gradient, dashboard illustration,
    # and topic-specific accent labels. This avoids empty placeholder screens.
    im=Image.new("RGB",(W,H))
    pix=im.load()
    top=(7,17,37); bottom=(15,43,68)
    for y in range(H):
        t=y/(H-1)
        c=tuple(int(top[k]*(1-t)+bottom[k]*t) for k in range(3))
        for x in range(W): pix[x,y]=c
    d=ImageDraw.Draw(im,"RGBA")
    # Subtle technical grid and decorative rings.
    for x in range(0,W,80): d.line((x,0,x,H),fill=(66,115,151,22),width=1)
    for y in range(0,H,80): d.line((0,y,W,y),fill=(66,115,151,22),width=1)
    d.ellipse((1120,-300,2020,600),outline=(24,192,165,80),width=8)
    d.ellipse((1230,-210,1910,470),outline=(255,203,72,70),width=5)
    d.ellipse((-280,500,330,1110),outline=(36,155,173,60),width=8)
    d.text((82,70),"EARNING ONLINE KE  /  2026 FIELD GUIDE",font=font(26,True),fill=(80,221,195,255))
    title=item.get("title","Online work guide")
    title_lines=wrap(d,title.upper(),font(66,True),760)
    yy=190
    for line in title_lines[:3]:
        d.text((80,yy),line,font=font(66,True),fill=(255,218,92,255),stroke_width=1,stroke_fill=(8,20,40,255))
        yy+=82
    sub=item.get("subtitle","Practical platform and application guidance")
    for line in wrap(d,sub,font(30),720)[:3]:
        d.text((84,yy+16),line,font=font(30),fill=(225,237,246,255)); yy+=44
    # Browser/dashboard illustration on the right.
    x0,y0,x1,y1=1030,145,1810,670
    d.rounded_rectangle((x0+16,y0+18,x1+16,y1+18),radius=32,fill=(0,0,0,90))
    d.rounded_rectangle((x0,y0,x1,y1),radius=30,fill=(238,245,249,255),outline=(255,255,255,160),width=3)
    d.rounded_rectangle((x0,y0,x1,y0+76),radius=30,fill=(24,43,65,255))
    d.rectangle((x0,y0+42,x1,y0+76),fill=(24,43,65,255))
    for j,col in enumerate([(255,104,104,255),(255,203,72,255),(40,205,162,255)]):
        d.ellipse((x0+28+j*36,y0+25,x0+48+j*36,y0+45),fill=col)
    d.rounded_rectangle((x0+180,y0+22,x1-36,y0+51),radius=12,fill=(255,255,255,28))
    d.text((x0+44,y0+108),"YOUR NEXT ONLINE PROJECT",font=font(24,True),fill=(29,57,79,255))
    # Three project cards.
    labels=["PROFILE","QUALIFY","GET PAID"]
    accents=[(24,177,151,255),(53,133,207,255),(231,170,43,255)]
    for j in range(3):
        bx=x0+38+j*238
        d.rounded_rectangle((bx,y0+160,bx+210,y0+360),radius=20,fill=(255,255,255,255),outline=(202,216,226,255),width=2)
        d.ellipse((bx+70,y0+183,bx+140,y0+253),fill=accents[j])
        if j==0:
            d.ellipse((bx+94,y0+198,bx+116,y0+220),fill=(255,255,255,255))
            d.arc((bx+82,y0+215,bx+128,y0+250),180,360,fill=(255,255,255,255),width=7)
        elif j==1:
            d.line((bx+86,y0+220,bx+100,y0+235,bx+126,y0+199),fill=(255,255,255,255),width=9)
        else:
            d.text((bx+86,y0+194),"$",font=font(45,True),fill=(255,255,255,255))
        d.text((bx+30,y0+272),labels[j],font=font(21,True),fill=(28,51,70,255))
        d.rounded_rectangle((bx+28,y0+310,bx+182,y0+320),radius=5,fill=(190,207,218,255))
        d.rounded_rectangle((bx+28,y0+333,bx+143,y0+343),radius=5,fill=(211,223,231,255))
    d.rounded_rectangle((x0+38,y0+390,x1-38,y0+485),radius=18,fill=(224,239,241,255))
    d.text((x0+70,y0+410),"CHECK THE COUNTRY  •  READ THE TERMS  •  APPLY SAFELY",font=font(20,True),fill=(23,95,100,255))
    # Footer accent, separate from the lower-third caption overlay.
    d.rounded_rectangle((82,620,480,670),radius=24,fill=(17,151,139,220))
    d.text((108,630),"REAL SITES  /  PRACTICAL STEPS",font=font(20,True),fill=(255,255,255,255))
    return im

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
    manifest=[]; srt=[]; chapter_titles=[]; offset=0.0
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
        duration=float(probe.strip())
        if item in CFG["sites"]:
            idx=CFG["sites"].index(item)+1
            title=f"{idx}. {item['name']}"
            subtitle=item["tagline"]
            bullets=item["bullets"]
            src=ASSETS/(item["id"]+".jpg")
            url=item.get("captured_url",item["url"])
        else:
            title=item["title"]; subtitle=item["subtitle"]; bullets=item["bullets"]
            src=OUT/f"titlecard_{i:02d}.jpg"
            make_visual_card(item,i).save(src,quality=94)
            url=None
        chapter_titles.append(title)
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
    cmd=["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),*audios,"-filter_complex",filtergraph,"-map","0:v:0","-map","[aout]","-r",str(CFG.get("fps",30)),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(OUT/"earning-online-ke-2026.mp4")]
    run(cmd)
    # Thumbnail from the actual intro frame.
    Image.open(manifest[0][0]).resize((1280,720)).save(OUT/"thumbnail.jpg",quality=90)
    (OUT/"manifest.json").write_text(json.dumps({"voice":VOICE,"duration_seconds":offset,"slides":len(manifest),"screenshots":[{k:v for k,v in x.items() if k in ("id","name","captured_url","capture_warning")} for x in CFG["sites"]]},indent=2))
    if CFG.get("youtube"):
        meta=dict(CFG["youtube"])
        chapter_rows=[]
        chapter_time=0.0
        for chapter_title,(_,chapter_duration,_) in zip(chapter_titles,manifest):
            seconds=int(chapter_time)
            chapter_rows.append(f"{seconds//3600}:{(seconds%3600)//60:02d}:{seconds%60:02d} {chapter_title}")
            chapter_time+=chapter_duration
        meta["description"]=meta["description"].rstrip()+"\n\nCHAPTERS:\n"+"\n".join(chapter_rows)
        (OUT/"youtube_metadata.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False))
        (OUT/"chapters.txt").write_text("\n".join(chapter_rows)+"\n",encoding="utf-8")
    report=["# Research and verification notes", "", f"Research episode: {CFG.get('topic','')}", f"Checked: {datetime.now().date().isoformat()}", "", "## Platform checks"]
    for item in CFG["sites"]:
        report.extend([f"### {item['name']}", item.get("tagline",""), item.get("narration",""), "Sources: "+", ".join(item.get("source_urls",[])), "Capture: "+item.get("captured_url","not recorded")])
        if item.get("capture_warning"): report.append("Screenshot note: "+item["capture_warning"])
        report.append("")
    (OUT/"research-notes.md").write_text("\n".join(report),encoding="utf-8")
    print(json.dumps({"video":str(OUT/"earning-online-ke-2026.mp4"),"thumbnail":str(OUT/"thumbnail.jpg"),"captions":str(OUT/"video.srt"),"metadata":str(OUT/"youtube_metadata.json"),"research_notes":str(OUT/"research-notes.md"),"duration_seconds":offset,"slides":len(manifest),"voice":VOICE}))
if __name__=="__main__": asyncio.run(main())
