"""
This module contains the Playwright-based web browsing tool for the agent.
"""
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright, Page
import json

async def handle_cookie_banner(page: Page) -> Optional[str]:
    """
    Attempt to handle any cookie consent banners on the page.
    Returns a message describing what action was taken, if any.
    """
    # Common cookie banner button selectors
    selectors = [
        "button:has-text('Accept')",
        "button:has-text('Accept All')",
        "button:has-text('Accept Cookies')",
        ".cookie-accept",
        "#cookie-accept",
        "[aria-label*='Accept cookies']"
    ]
    
    for selector in selectors:
        try:
            banner = page.locator(selector)
            if await banner.count() > 0:
                await banner.first.wait_for(state="visible", timeout=2000)
                await banner.first.click()
                return f"Handled cookie banner using selector: {selector}"
        except Exception:
            continue
    
    return None

async def navigate_site(url: str, debug: bool = False) -> Dict[str, Any]:
    """
    Visits the given URL and simulates a user navigating the page by clicking links or buttons.
    Uses Playwright's recommended Locator API for better reliability.
    
    Args:
        url (str): The starting webpage URL to visit.
        debug (bool): If True, runs in headed mode with DevTools and slower actions.
        
    Returns:
        Dict[str, Any]: A dictionary with 'status' and 'actions' keys, where 'actions' is a 
        summary of steps taken (or 'error_message' if an error occurred).
    """
    try:
        steps = []
        async with async_playwright() as p:
            # Launch browser with debugging options if requested
            browser = await p.chromium.launch(
                headless=not debug,
                slow_mo=100 if debug else 50
            )
            context = await browser.new_context()
            page = await context.new_page()
            
            # Enable console logging in debug mode
            if debug:
                page.on("console", lambda msg: print(f"BROWSER LOG: {msg.text}"))
                await page.pause()  # Opens DevTools for inspection
            
            # Step 1: Navigate to the initial URL and wait for network idle
            await page.goto(url, wait_until="networkidle")
            if debug:
                print(f"Page HTML after load:\n{await page.content()}")
            steps.append(f"Opened {url}")
            
            # Handle any cookie banners first
            banner_result = await handle_cookie_banner(page)
            if banner_result:
                steps.append(banner_result)
            
            # Step 2: Click the first link on the page, if any
            first_link = page.locator("a[href]")
            if await first_link.count() > 0:
                # Wait for the link to be visible and stable
                await first_link.first.wait_for(state="visible", timeout=5000)
                link_text = (await first_link.first.inner_text() or "link").strip()[:30]
                if debug:
                    print(f"Found link with text: {link_text}")
                await first_link.first.click()
                await page.wait_for_load_state("networkidle")
                new_url = page.url
                steps.append(f'Clicked link "{link_text}" and navigated to {new_url}')
            
            # Step 3: Click the first button on the page, if any
            first_button = page.locator("button:visible")
            if await first_button.count() > 0:
                # Wait for the button to be visible and stable
                await first_button.first.wait_for(state="visible", timeout=5000)
                btn_text = (await first_button.first.inner_text() or "button").strip()[:30]
                if debug:
                    print(f"Found button with text: {btn_text}")
                await first_button.first.click()
                await page.wait_for_load_state("networkidle")
                steps.append(f'Clicked button "{btn_text}" on page')
            
            # Get the final page title and URL
            final_title = await page.title()
            final_url = page.url
            steps.append(f"Final page: {final_title} ({final_url})")
            
            # Clean up
            await context.close()
            await browser.close()
            
            return {
                "status": "success",
                "actions": " → ".join(steps),
                "final_url": final_url,
                "final_title": final_title
            }
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"An error occurred: {str(e)}"
        }
