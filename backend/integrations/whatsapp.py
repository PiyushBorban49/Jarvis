import pywhatkit
import time
import asyncio
from typing import Optional
from playwright.async_api import async_playwright

def send_whatsapp_message(phone_no: str, message: str, wait_time: int = 15) -> dict:
    """
    Send a WhatsApp message.
    Note: This opens a browser window.
    """
    try:
        # Check formatting
        if not phone_no.startswith("+"):
            return {"error": "Phone number must start with +countrycode"}
            
        print(f"Sending WhatsApp message to {phone_no}...")
        pywhatkit.sendwhatmsg_instantly(phone_no, message, wait_time, tab_close=True)
        return {"status": "Message scheduled/sent via web.whatsapp.com"}
    except Exception as e:
        return {"error": str(e)}

async def send_whatsapp_to_name(name: str, message: str, image_path: Optional[str] = None) -> dict:
    """
    Send a WhatsApp message by searching for a contact name.
    Optional: Attach an image if image_path is provided.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = await context.new_page()
        
        try:
            print(f"Navigating to WhatsApp Web to find '{name}'...")
            await page.goto("https://web.whatsapp.com")
            
            # Wait for search box or QR code
            try:
                await page.wait_for_selector("div[contenteditable='true'][data-tab='3']", timeout=30000)
            except:
                # Might be QR code screen
                print("⏳ Waiting for QR scan (30s max)...")
                try:
                    await page.wait_for_selector("div[contenteditable='true'][data-tab='3']", timeout=30000)
                except:
                    return {"error": "Timeout waiting for WhatsApp to load. Please ensure you are logged in."}

            # Search for contact - try multiple selectors
            search_box_selectors = [
                "div[contenteditable='true'][data-tab='3']",
                "div[aria-label='Search input text']",
                "div[id='side'] div[role='textbox']",
                "div.lexical-rich-text-input div[contenteditable='true']"
            ]
            
            search_box = None
            for sel in search_box_selectors:
                try:
                    search_box = await page.wait_for_selector(sel, timeout=5000)
                    if search_box:
                        break
                except:
                    continue
            
            if not search_box:
                return {"error": "Could not find WhatsApp search box."}

            await search_box.click()
            await search_box.fill(name)
            await page.keyboard.press("Enter")
            await asyncio.sleep(3) # Wait for results
            
            # Find and click the contact in the results
            try:
                contact_selector = f"span[title='{name}']"
                contact = await page.wait_for_selector(contact_selector, timeout=5000)
                await contact.click()
                await asyncio.sleep(1)
            except:
                await page.keyboard.press("ArrowDown")
                await page.keyboard.press("Enter")
                await asyncio.sleep(1)
            
            # If image_path is provided, attach the image
            if image_path and os.path.exists(image_path):
                print(f"📎 Attaching image: {image_path}")
                try:
                    # Click the attach button (plus icon or paperclip)
                    attach_btn = await page.wait_for_selector("div[title='Attach'], span[data-icon='plus'], span[data-icon='attach-menu-plus']", timeout=5000)
                    await attach_btn.click()
                    
                    # Wait for the file input
                    # WhatsApp often uses a hidden input[type='file']
                    file_input = await page.wait_for_selector("input[type='file'][accept*='image']", timeout=5000)
                    await file_input.set_input_files(image_path)
                    
                    # Wait for image to upload/preview to appear
                    await asyncio.sleep(2)
                    
                    # The message box for image caption is different
                    caption_box = await page.wait_for_selector("div[contenteditable='true'][data-tab='10'], div[aria-placeholder='Add a caption']", timeout=5000)
                    if caption_box:
                        await caption_box.fill(message)
                except Exception as img_err:
                    print(f"Warning: Failed to attach image, falling back to text: {img_err}")
                    # Fallback to normal text box if attachment failed
                    message_box = await page.wait_for_selector("div[contenteditable='true'][data-tab='10']", timeout=5000)
                    await message_box.fill(message)
            else:
                # Type message in standard box
                message_box_selectors = [
                    "div[contenteditable='true'][data-tab='10']",
                    "div[contenteditable='true'][title='Type a message']",
                    "div[aria-placeholder='Type a message']"
                ]
                
                message_box = None
                for sel in message_box_selectors:
                    try:
                        message_box = await page.wait_for_selector(sel, timeout=5000)
                        if message_box:
                            break
                    except:
                        continue
                
                if not message_box:
                    return {"error": "Could not find WhatsApp message input box."}

                await message_box.click()
                await message_box.fill(message)
            
            await page.keyboard.press("Enter")
            
            print(f"✅ Message sent to {name} successfully.")
            await asyncio.sleep(3) # Wait for send
            return {"status": f"Message sent to {name}"}
            
        except Exception as e:
            print(f"WhatsApp Error: {e}")
            return {"error": str(e)}
        finally:
            await browser.close()
