import './assets/main.css'

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'

// Log errors to main process
window.onerror = (msg, url, lineNo, columnNo, error) => {
  window.electron.send('renderer-error', { msg, url, lineNo, columnNo, stack: error?.stack })
  return false
}

window.onunhandledrejection = (event) => {
  window.electron.send('renderer-error', {
    msg: 'Unhandled Promise Rejection',
    reason: event.reason
  })
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>
)
