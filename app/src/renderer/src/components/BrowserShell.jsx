import { useState, useEffect } from "react";

export default function BrowserShell() {
    const [url, setUrl] = useState("Loading...");
    const [status, setStatus] = useState("Idle");
    const [thought, setThought] = useState("");

    useEffect(() => {
        // 1. Listen for URL changes from the NATIVE webview (below us)
        window.electron.on("browser-url-changed", (newUrl) => {
            console.log("Native URL changed:", newUrl);
            setUrl(newUrl);
        });

        // 2. Listen for navigation commands from Jarvis (Backend -> React -> Here)
        window.electron.on("browser-navigate", (targetUrl) => {
            console.log("Jarvis requesting navigation to:", targetUrl);
            setUrl(targetUrl);
        });

        window.electron.on("browser-thought", (text) => {
            setThought(text);
            setStatus(text); // Also sync status for visual consistency
        });

        return () => {
            window.electron.removeAllListeners("browser-url-changed");
            window.electron.removeAllListeners("browser-navigate");
            window.electron.removeAllListeners("browser-thought");
        };
    }, []);

    return (
        <div className="browser-shell-toolbar" style={{
            height: '70px',
            width: '100vw',
            display: 'flex',
            flexDirection: 'column',
            background: '#1a1a1a',
            color: 'white',
            overflow: 'hidden',
            borderBottom: '1px solid #3d3d3d'
        }}>
            {/* URL BAR */}
            <div className="url-bar" style={{
                flex: 1,
                padding: '0.5rem 0.75rem',
                background: '#2d2d2d',
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem'
            }}>
                <div style={{ display: 'flex', gap: '0.375rem', padding: '0 0.5rem' }}>
                    <div style={{ width: '0.72rem', height: '0.72rem', borderRadius: '50%', background: '#ff5f57' }}></div>
                    <div style={{ width: '0.72rem', height: '0.72rem', borderRadius: '50%', background: '#febc2e' }}></div>
                    <div style={{ width: '0.72rem', height: '0.72rem', borderRadius: '50%', background: '#28c840' }}></div>
                </div>

                <div style={{
                    flex: 1,
                    background: '#1a1a1a',
                    padding: '0.3rem 1rem',
                    borderRadius: '9999px',
                    fontSize: '0.8rem',
                    color: '#6cf0ff',
                    border: '1px solid #444',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    fontFamily: 'monospace'
                }}>
                    {url}
                </div>

                <div style={{
                    fontSize: '11px',
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em',
                    color: '#6cf0ff',
                    padding: '0.2rem 0.6rem',
                    borderRadius: '4px',
                    background: 'rgba(108,240,255,0.1)',
                    border: '1px solid rgba(108,240,255,0.3)',
                    maxWidth: '300px',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap'
                }}>
                    {thought || status}
                </div>
            </div>

            {/* PROXY AGENT STATUS LINE (Thin bottom line) */}
            <div style={{ height: '2px', background: '#333', position: 'relative' }}>
                {status.includes("Navigating") && (
                    <div style={{
                        position: 'absolute',
                        height: '100%',
                        width: '30%',
                        background: '#6cf0ff',
                        boxShadow: '0 0 8px #6cf0ff',
                        animation: 'pulse 1.5s infinite linear'
                    }}></div>
                )}
            </div>

            <style>{`
        @keyframes pulse {
          0% { left: -30%; }
          100% { left: 100%; }
        }
      `}</style>
        </div>
    );
}
