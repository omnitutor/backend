from __future__ import annotations

import asyncio
import base64
import os
from typing import Optional
from uuid import UUID

import httpx
import structlog
from playwright.async_api import async_playwright, Browser

from app.models.schemas import SessionConfig
from app.services.session_manager import SessionManager, SessionState
from app.services.database import SupabaseService

logger = structlog.get_logger(__name__)

# Base URL of this backend for the navigator API (screenshot -> next click).
# Default works when the bot runs in the same process/container as the API.
NAVIGATOR_BASE_URL = os.environ.get("NAVIGATOR_BASE_URL", "http://127.0.0.1:8080")

CHROME_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

MAX_JOIN_STEPS = 40
JOIN_STEP_DELAY_SEC = 2.0


async def _join_meet(
    session_id: UUID,
    config: SessionConfig,
    manager: SessionManager,
    db: Optional[SupabaseService],
) -> None:
    """
    Long-lived background task that launches Chromium, navigates to the Meet link,
    uses the navigator (vision) API to click Join / Ask to join / name field etc.,
    and keeps the meeting tab open for the session.
    """
    if not config.meeting_link:
        logger.warning("No meeting_link provided; skipping Meet bot launch", session_id=str(session_id))
        return

    try:
        await manager.transition(session_id, SessionState.CONNECTING, db=db)
    except Exception:
        logger.exception("Failed to transition session to CONNECTING", session_id=str(session_id))

    try:
        async with async_playwright() as p:
            browser: Browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--use-fake-ui-for-media-stream",
                    "--use-fake-device-for-media-stream",
                    "--autoplay-policy=no-user-gesture-required",
                ],
            )

            context = await browser.new_context(
                user_agent=CHROME_USER_AGENT,
                permissions=["microphone", "camera"],
            )
            page = await context.new_page()

            logger.info("Meet bot navigating to meeting link", session_id=str(session_id), url=config.meeting_link)
            await page.goto(config.meeting_link, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)

            # Drive the join flow using the navigator API: screenshot -> get action -> click until joined
            joined = False
            for step in range(MAX_JOIN_STEPS):
                try:
                    screenshot_bytes = await page.screenshot(type="png")
                    image_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
                except Exception as e:
                    logger.warning("Meet bot screenshot failed", step=step, error=str(e), session_id=str(session_id))
                    await asyncio.sleep(JOIN_STEP_DELAY_SEC)
                    continue

                async with httpx.AsyncClient(timeout=30.0) as client:
                    try:
                        r = await client.post(
                            f"{NAVIGATOR_BASE_URL}/api/v1/navigator/calculate-action",
                            json={"image": image_b64, "context": "google-meet-join"},
                        )
                        r.raise_for_status()
                        data = r.json()
                    except Exception as e:
                        logger.warning("Meet bot navigator API failed", step=step, error=str(e), session_id=str(session_id))
                        await asyncio.sleep(JOIN_STEP_DELAY_SEC)
                        continue

                status = data.get("status", "pending")
                point = data.get("point")
                label = data.get("label")

                if status == "joined":
                    joined = True
                    logger.info("Meet bot joined meeting (navigator)", session_id=str(session_id))
                    break

                if status == "continue" and isinstance(point, list) and len(point) == 2:
                    x, y = int(point[0]), int(point[1])
                    try:
                        await page.mouse.click(x, y)
                        logger.debug("Meet bot clicked", x=x, y=y, label=label, session_id=str(session_id))
                    except Exception as e:
                        logger.warning("Meet bot click failed", x=x, y=y, error=str(e), session_id=str(session_id))
                # status == "pending" or no point: just wait and retry

                await asyncio.sleep(JOIN_STEP_DELAY_SEC)

            if joined:
                try:
                    await manager.transition(session_id, SessionState.CONNECTED, db=db)
                except Exception:
                    logger.exception("Failed to transition session to CONNECTED", session_id=str(session_id))
            else:
                logger.warning("Meet bot did not reach joined state", steps=MAX_JOIN_STEPS, session_id=str(session_id))

            # Keep the Meet tab open for the lifetime of the session
            while True:
                await asyncio.sleep(10)

    except Exception as e:
        logger.exception("Meet bot failed", error=str(e), session_id=str(session_id))
        try:
            await manager.transition(session_id, SessionState.INTERRUPTED, db=db)
        except Exception:
            logger.exception("Failed to transition session to INTERRUPTED", session_id=str(session_id))


def launch_meet_bot_for_session(
    session_id: UUID,
    config: SessionConfig,
    manager: SessionManager,
    db: Optional[SupabaseService],
) -> None:
    """
    Fire-and-forget helper used by the HTTP layer.

    It schedules the Meet bot join logic on the running event loop
    without blocking the POST /sessions response.
    """
    loop = asyncio.get_event_loop()
    loop.create_task(_join_meet(session_id=session_id, config=config, manager=manager, db=db))

