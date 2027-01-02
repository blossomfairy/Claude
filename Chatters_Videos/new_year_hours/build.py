"""Happy New Year + holiday hours: feed 1080x1350, story 1080x1920, 8.5 s motion version.
Background: Adobe Stock 1335305186 (real fireworks over water, free, isGenTech false), raw kept in the scratchpad."""
import os, subprocess, sys
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(D), "asma_silver"))
from build import X264, ov  # noqa: E402  shared type, logo and encode settings
S = "/tmp/claude-0/s/092276988535/scratchpad/ny"; STILL, T0, DUR = 24.75, 17.1, 8.5


def rows(y, k=1.0):
    title = [(y, "Happy New Year", "se", 136), (y + 110 * k, "from all of us at Chatters Lawson Heights", "sc", 80)]
    hours = [(y + 245 * k, "Thursday, December 31: open 10 am – 5 pm", "sa", 42), (y + 315 * k, "Friday, January 1: closed", "sa", 42),
             (y + 385 * k, "Saturday, January 2: regular hours", "sa", 42)]
    return title, hours


def still(h, y, k, logo_y, crop_y, dim, name):
    f = f"{S}/still.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(STILL), "-i", f"{S}/f1.mov", "-frames:v", "1", f], check=True)
    im = Image.open(f).convert("RGB").crop((0, crop_y, 875, crop_y + round(h * 875 / 1080))).resize((1080, h), Image.LANCZOS).convert("RGBA"); t, hr = rows(y, k)
    im.alpha_composite(ov(t + hr, h, logo=(logo_y, .34), dim=dim)); im.convert("RGB").save(f"{D}/{name}", quality=95, subsampling=0)


still(1350, 800, .92, 1205, 325, (600, 1000, .9), "CHATTERS_new_year_hours_feed.jpg")
still(1920, 1010, 1, 1450, 235, (850, 1250, .9), "CHATTERS_new_year_hours_story.jpg")
t, hr = rows(1010)
ov(t, dim=(850, 1250, .85)).save(f"{S}/t1.png"); ov(hr, logo=(1450, .34)).save(f"{S}/t2.png")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(T0), "-t", str(DUR), "-i", f"{S}/f1.mov", "-loop", "1", "-framerate", "30", "-i", f"{S}/t1.png", "-loop", "1", "-framerate", "30", "-i", f"{S}/t2.png",
                "-filter_complex", "[0:v]fps=30,crop=875:1556:0:235,scale=1080:1920:flags=lanczos,setsar=1[v];[2:v]format=rgba,fade=in:st=1.0:d=0.5:alpha=1[h];[v][1:v]overlay[a];[a][h]overlay=format=auto",
                "-frames:v", str(int(DUR * 30))] + X264 + ["-movflags", "+faststart", f"{D}/CHATTERS_new_year_hours_reel_SILENT.mp4"], check=True)
