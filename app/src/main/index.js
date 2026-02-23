const { app, shell, BrowserWindow, ipcMain, BrowserView } = require('electron')
const path = require('path')

let mainWindow
let browserView
let browserWindow

const isDev = !app.isPackaged

ipcMain.on('renderer-error', (event, error) => {
  console.error('[Renderer-Error]:', JSON.stringify(error, null, 2))
})

process.on('unhandledRejection', (reason, promise) => {
  console.error('[Main-Process] Unhandled Rejection at:', promise, 'reason:', reason)
})

process.on('uncaughtException', (error) => {
  console.error('[Main-Process] Uncaught Exception:', error)
})

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 900,
    show: false,
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, '../preload/index.js'),
      sandbox: false
    },
    titleBarStyle: 'hidden'
  })

  mainWindow.on('ready-to-show', () => {
    mainWindow.show()
  })

  mainWindow.webContents.setWindowOpenHandler((details) => {
    shell.openExternal(details.url)
    return { action: 'deny' }
  })

  if (isDev && process.env['ELECTRON_RENDERER_URL']) {
    mainWindow.loadURL(process.env['ELECTRON_RENDERER_URL'])
  } else {
    mainWindow.loadFile(path.join(__dirname, '../renderer/index.html'))
  }
}


app.whenReady().then(() => {
  createWindow()

  // --- Jarvis Browser Shell IPC ---
  ipcMain.handle('open-browser', (event, url) => {
    console.log('[Main] Handling open-browser:', url)
    if (browserWindow) {
      console.log('[Main] browserWindow already exists, showing...')
      browserWindow.show()
      if (url) {
        let targetUrl = url
        if (url.includes('url=')) {
          const params = new URL(url, 'http://localhost').searchParams
          targetUrl = params.get('url') || url
        }
        // Update the view's content
        browserView.webContents.loadURL(targetUrl).catch(e => console.error('[Main] BrowserView Re-load failed:', e))

        // Also update the toolbar window to reflect the new URL in address bar
        const toolbarUrl = `${process.env['ELECTRON_RENDERER_URL']}/#/browser?url=${encodeURIComponent(targetUrl)}`
        browserWindow.loadURL(toolbarUrl).catch(e => console.error('[Main] BrowserWindow toolbar re-load failed:', e))
      }
      return
    }

    browserWindow = new BrowserWindow({
      width: 1200,
      height: 900,
      title: 'Jarvis Browser Shell',
      show: true, // Explicitly show
      webPreferences: {
        preload: path.join(__dirname, '../preload/index.js'),
        sandbox: false,
        partition: 'persist:jarvis' // Ensures logins/cookies are saved
      }
    })

    let targetUrl = 'https://www.google.com'
    if (url && url.includes('url=')) {
      const params = new URL(url, 'http://localhost').searchParams
      targetUrl = params.get('url') || targetUrl
    }

    browserView = new BrowserView()
    browserWindow.setBrowserView(browserView)
    const bounds = browserWindow.getBounds()
    browserView.setBounds({ x: 0, y: 70, width: bounds.width, height: bounds.height - 70 })
    browserView.setAutoResize({ width: true, height: true })
    browserView.webContents.loadURL(targetUrl).catch(e => console.error('BrowserView Initial load failed:', e))

    const toolbarUrl = `${process.env['ELECTRON_RENDERER_URL']}/#/browser?url=${encodeURIComponent(targetUrl)}`
    browserWindow.loadURL(toolbarUrl).catch(e => console.error('BrowserWindow toolbar load failed:', e))

    browserWindow.on('closed', () => {
      browserWindow = null
      browserView = null
    })

    browserView.webContents.on('did-navigate', (e, navigationUrl) => {
      browserWindow.webContents.send('browser-url-changed', navigationUrl)
    })
  })

  ipcMain.on('browser-navigate', (event, url) => {
    console.log('[Main] Navigating to:', url)
    if (browserView) browserView.webContents.loadURL(url).catch(e => console.error('[Main] Browser Navigate failed:', e))
  })

  ipcMain.on('browser-click', (event, { target, x, y }) => {
    if (!browserView) return

    // If coordinates are provided, click at that location
    if (x !== undefined && y !== undefined) {
      browserView.webContents.sendInputEvent({ type: 'mousedown', x, y, button: 'left', clickCount: 1 })
      browserView.webContents.sendInputEvent({ type: 'mouseup', x, y, button: 'left', clickCount: 1 })
      return
    }

    const script = `
      (function() {
        try {
          const rawTarget = ${JSON.stringify(target)};
          const target = (rawTarget || '').toString().toLowerCase();
          if (!target) return false;
          
          let el;
          // 0. Try as numeric index (from hybrid metadata)
          if (!isNaN(target) && target.trim() !== '') {
            const index = parseInt(target);
            const allElements = document.querySelectorAll('*');
            if (allElements[index]) el = allElements[index];
          }

          // 1. Try as CSS selector
          if (!el) {
            try {
              el = document.querySelector(rawTarget);
            } catch(e) {}
          }
          
          // 2. Try search by text
          if (!el) {
            const items = Array.from(document.querySelectorAll('button, a, [role="button"], span, div, input[type="button"], input[type="submit"]'));
            el = items.find(i => (i.innerText || '').trim().toLowerCase().includes(target));
          }
          
          if (el) {
            el.focus();
            el.click();
            return true;
          }
          return false;
        } catch(err) {
          console.error('JS Click Error:', err);
          return false;
        }
      })()
    `
    browserView.webContents.executeJavaScript(script).catch((err) => {
      console.error('Failed to execute click script:', err)
    })
  })

  ipcMain.on('browser-type', (event, { target, text }) => {
    if (!browserView) return
    const script = `
      (function() {
        try {
          const rawTarget = ${JSON.stringify(target)};
          const text = ${JSON.stringify(text || '')};
          const target = (rawTarget || '').toString().toLowerCase();
          if (!target) return false;

          let el;
          // 0. Try as numeric index (from hybrid metadata)
          if (!isNaN(target) && target.trim() !== '') {
            const index = parseInt(target);
            const allElements = document.querySelectorAll('*');
            if (allElements[index]) el = allElements[index];
          }

          // 1. Try as CSS selector
          if (!el) {
            try {
              el = document.querySelector(rawTarget);
            } catch(e) {}
          }
          
          // 2. Try search by label text or placeholder
          if (!el) {
            const inputs = Array.from(document.querySelectorAll('input, textarea, [contenteditable="true"]'));
            el = inputs.find(i => {
              const placeholder = (i.getAttribute('placeholder') || '').toLowerCase();
              const ariaLabel = (i.getAttribute('aria-label') || '').toLowerCase();
              return placeholder.includes(target) || ariaLabel.includes(target);
            });
          }
          
          if (el) {
            el.focus();
            el.value = text;
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
          }
          return false;
        } catch(err) {
          console.error('JS Type Error:', err);
          return false;
        }
      })()
    `
    browserView.webContents.executeJavaScript(script).catch((err) => {
      console.error('Failed to execute type script:', err)
    })
  })

  ipcMain.on('browser-scroll', (event, { direction }) => {
    if (!browserView) return
    const amount = direction === 'down' ? 500 : -500
    browserView.webContents.executeJavaScript(`window.scrollBy(0, ${amount})`).catch((err) => {
      console.error('Failed to execute scroll script:', err)
    })
  })

  ipcMain.on('browser-thought', (event, thought) => {
    if (browserWindow) {
      browserWindow.webContents.send('browser-thought', thought)
    }
  })

  ipcMain.handle('get-browser-metadata', async () => {
    if (!browserView) return null

    const script = `
      (function() {
        try {
          const dpr = window.devicePixelRatio;
          const allElements = Array.from(document.querySelectorAll('*'));
          
          return allElements.map((el, index) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            const tagName = el.tagName.toLowerCase();
            const role = el.getAttribute('role') || "";
            
            // Smarter interactive detection (learned from browser-use)
            const isClickable = [
              'button', 'a', 'input', 'select', 'textarea', 'details', 'summary'
            ].includes(tagName) || 
            ['button', 'link', 'checkbox', 'menuitem', 'option', 'tab', 'combobox', 'searchbox'].includes(role.toLowerCase()) ||
            style.cursor === 'pointer' ||
            el.onclick != null ||
            el.getAttribute('contenteditable') === 'true';

            if (!isClickable && tagName !== 'body' && tagName !== 'html') return null;

            return {
              index: index,
              tag: tagName,
              type: el.getAttribute('type') || "",
              role: role,
              text: (el.innerText || el.value || "").trim().substring(0, 150),
              placeholder: el.getAttribute('placeholder') || "",
              ariaLabel: el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('name') || "",
              expanded: el.getAttribute('aria-expanded') || "",
              id: el.id || "",
              visible: rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0',
              rect: {
                x: Math.round(rect.left),
                y: Math.round(rect.top),
                width: Math.round(rect.width),
                height: Math.round(rect.height)
              },
              dpr: dpr
            };
          }).filter(item => item && item.visible);
        } catch (e) {
          console.error('Metadata Script Error:', e);
          return [];
        }
      })()
    `
    try {
      return await browserView.webContents.executeJavaScript(script)
    } catch (err) {
      console.error('[Main] Metadata extraction failed:', err)
      return []
    }
  })

  ipcMain.handle('get-browser-screenshot', async () => {
    if (!browserView) return null
    try {
      const image = await browserView.webContents.capturePage()
      return image.toDataURL() // returns data:image/png;base64,...
    } catch (err) {
      console.error('Screenshot error:', err)
      return null
    }
  })

  app.on('activate', function () {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})
