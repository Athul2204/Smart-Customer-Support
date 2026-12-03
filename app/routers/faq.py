# app/routers/faq.py
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.config import get_db
from app.models.faq import FAQ

router = APIRouter()


class FAQSearch(BaseModel):
    query: str


@router.post("/faq/search")
def faq_search(body: FAQSearch, db: Session = Depends(get_db)):
    query = body.query.lower().strip()
    if not query:
        faqs = db.query(FAQ).limit(5).all()
    else:
        keywords = query.split()
        all_faqs = db.query(FAQ).all()
        scored = []
        for faq in all_faqs:
            text = (faq.question + " " + faq.answer).lower()
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                scored.append((score, faq))
        scored.sort(key=lambda x: x[0], reverse=True)
        faqs = [f for _, f in scored[:5]]

    return JSONResponse([{
        "id": f.id,
        "question": f.question,
        "answer": f.answer,
        "category": f.category
    } for f in faqs])


@router.get("/faq/all")
def faq_all(db: Session = Depends(get_db)):
    faqs = db.query(FAQ).all()
    return JSONResponse([{
        "id": f.id,
        "question": f.question,
        "answer": f.answer,
        "category": f.category
    } for f in faqs])


@router.get("/faq/seed")
def faq_seed(db: Session = Depends(get_db)):
    if db.query(FAQ).count() > 0:
        return {"status": "already seeded"}

    defaults = [
        FAQ(question="My laptop won't turn on at all — what should I do?",
            answer="First try a hard reset: hold the power button for 15 seconds. Then check your charger is connected and the outlet works. Remove any USB drives or peripherals. If still no response, the battery or power board may need service.",
            category="power"),
        FAQ(question="Why is my laptop battery draining so fast?",
            answer="Common causes: screen brightness too high, background apps running (check Task Manager), outdated drivers, or a degraded battery. Run 'powercfg /batteryreport' in CMD to check battery health. Adjust Power Plan to Balanced.",
            category="power"),
        FAQ(question="My laptop screen is flickering — how do I fix it?",
            answer="Update your display drivers via Device Manager. Try changing the refresh rate to 60Hz in Display Settings → Advanced. Disable hardware acceleration in browsers. If the issue persists on external monitors too, it may be a GPU issue.",
            category="display"),
        FAQ(question="Laptop is very slow and lagging. What can I do?",
            answer="Check startup programs (Task Manager → Startup tab → disable unwanted). Run a malware scan. Check available disk space (keep at least 10% free). If RAM is under 8GB, consider an upgrade. An SSD replacement dramatically improves speed.",
            category="performance"),
        FAQ(question="WiFi keeps disconnecting on my laptop",
            answer="Disable and re-enable the WiFi adapter in Device Manager. Forget the network and reconnect. Update WiFi drivers from the manufacturer website. Check if the issue occurs on other networks — if not, the problem is your router.",
            category="network"),
        FAQ(question="Some keyboard keys are not working",
            answer="Use compressed air under the keycaps to remove debris. Try an external USB keyboard to test if it's hardware or software. Update keyboard drivers in Device Manager. Check your language/keyboard layout settings.",
            category="keyboard"),
        FAQ(question="No sound coming from my laptop speakers",
            answer="Right-click the speaker icon → Sound Settings → ensure correct Output device is selected. Check volume mixer. Update Realtek/Intel audio drivers. Run the Windows Audio Troubleshooter from Settings → System → Sound.",
            category="audio"),
        FAQ(question="My hard drive / SSD is not detected",
            answer="Open Disk Management (right-click Start) to see if the drive appears. Update storage drivers in Device Manager. Run 'chkdsk C: /f /r' in CMD as admin. If the drive is external, try a different USB cable or port.",
            category="storage"),
        FAQ(question="Laptop is overheating and shutting down",
            answer="Clean the vents with compressed air. Ensure you're using the laptop on a hard flat surface, not on a bed. Apply new thermal paste if comfortable doing so. Use a cooling pad. Check that the CPU fan is running (use HWMonitor).",
            category="performance"),
        FAQ(question="Camera or webcam not working for video calls",
            answer="Go to Settings → Privacy → Camera and ensure apps have permission. Update camera drivers in Device Manager. Test in Windows Camera app first. If using a USB webcam, try a different port.",
            category="other"),
    ]
    db.add_all(defaults)
    db.commit()
    return {"status": "seeded", "count": len(defaults)}
