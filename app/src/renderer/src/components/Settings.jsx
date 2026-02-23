import { useState, useEffect } from 'react'
import { Mic, Cpu, Plug, ArrowLeft, Save, MessageSquare, Mail, Twitter, Linkedin, BookOpen, Music } from 'lucide-react'
import { Link } from 'react-router-dom'

const Settings = () => {
    const [settings, setSettings] = useState({
        llm: { model: "", temperature: 0.7 },
        voice: { volume: 1.0, speed: 1.0 },
        integrations: { moltbot: false, home_assistant: false },
        api_keys: { moltbot_url: "" }
    });
    const [status, setStatus] = useState("");

    useEffect(() => {
        fetch("http://127.0.0.1:8000/settings")
            .then(res => res.json())
            .then(data => setSettings(data))
            .catch(err => console.error("Failed to load settings", err));
    }, []);

    const handleChange = (section, key, value) => {
        setSettings(prev => ({
            ...prev,
            [section]: {
                ...prev[section],
                [key]: value
            }
        }));
    };

    const handleSave = async () => {
        setStatus('Saving...')
        try {
            const res = await fetch('http://127.0.0.1:8000/settings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(settings)
            })
            if (res.ok) setStatus('Saved!')
            else setStatus('Error saving.')
        } catch (e) {
            setStatus('Network error.')
        }
        setTimeout(() => setStatus(''), 2000)
    }

    return (
        <div className="settings-container">

            {/* Overlay */}
            <div className="settings-overlay" />

            {/* Content */}
            <div className="settings-content">
                <div className="flex items-center justify-between mb-8" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '2rem' }}>
                    <Link to="/" className="flex items-center text-cyan-400 hover:text-cyan-300 transition" style={{ display: 'flex', alignItems: 'center', color: '#22d3ee', textDecoration: 'none' }}>
                        <ArrowLeft className="mr-2" style={{ marginRight: '0.5rem' }} /> Back to Jarvis
                    </Link>
                    <h1 className="text-3xl font-bold tracking-widest text-cyan-500" style={{ fontSize: '1.875rem', fontWeight: 700, letterSpacing: '0.1em', color: '#06b6d4', margin: 0 }}>SYSTEM CONFIG</h1>
                </div>

                <div className="space-y-6" style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                    {/* LLM Section */}
                    <div className="bg-gray-900/40 backdrop-blur-md border border-cyan-900/50 p-6 rounded-lg shadow-lg shadow-cyan-900/30" style={{ background: 'rgba(17, 24, 39, 0.4)', backdropFilter: 'blur(12px)', border: '1px solid rgba(22, 78, 99, 0.5)', padding: '1.5rem', borderRadius: '0.5rem' }}>
                        <h2 className="text-xl flex items-center mb-4 text-cyan-400" style={{ fontSize: '1.25rem', display: 'flex', alignItems: 'center', marginBottom: '1rem', color: '#22d3ee' }}>
                            <Cpu className="mr-2" style={{ marginRight: '0.5rem' }} /> Neural Engine (LLM)
                        </h2>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
                            <div>
                                <label className="block text-sm text-gray-400 mb-1" style={{ display: 'block', fontSize: '0.875rem', color: '#9ca3af', marginBottom: '0.25rem' }}>Model Name</label>
                                <input
                                    type="text"
                                    value={settings.llm.model}
                                    onChange={(e) => handleChange("llm", "model", e.target.value)}
                                    style={{ width: '100%', background: 'black', border: '1px solid #374151', padding: '0.5rem', borderRadius: '0.25rem', color: '#cffafe', outline: 'none' }}
                                />
                            </div>
                            <div>
                                <label className="block text-sm text-gray-400 mb-1" style={{ display: 'block', fontSize: '0.875rem', color: '#9ca3af', marginBottom: '0.25rem' }}>Temperature</label>
                                <input
                                    type="number" step="0.1" min="0" max="1"
                                    value={settings.llm.temperature}
                                    onChange={(e) => handleChange("llm", "temperature", parseFloat(e.target.value))}
                                    style={{ width: '100%', background: 'black', border: '1px solid #374151', padding: '0.5rem', borderRadius: '0.25rem', color: '#cffafe', outline: 'none' }}
                                />
                            </div>
                        </div>
                    </div>

                    {/* Integrations Section */}
                    <div className="bg-gray-900/40 backdrop-blur-md border border-cyan-900/50 p-6 rounded-lg shadow-lg shadow-cyan-900/30" style={{ background: 'rgba(17, 24, 39, 0.4)', backdropFilter: 'blur(12px)', border: '1px solid rgba(22, 78, 99, 0.5)', padding: '1.5rem', borderRadius: '0.5rem' }}>
                        <h2 className="text-xl flex items-center mb-4 text-cyan-400" style={{ fontSize: '1.25rem', display: 'flex', alignItems: 'center', marginBottom: '1rem', color: '#22d3ee' }}>
                            <Plug className="mr-2" style={{ marginRight: '0.5rem' }} /> External Uplinks
                        </h2>
                        <div className="space-y-4" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                            <div className="flex items-center justify-between p-3 bg-black/50 rounded border border-gray-800" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0.75rem', background: 'rgba(0, 0, 0, 0.5)', borderRadius: '0.25rem', border: '1px solid #1f2937' }}>
                                <div>
                                    <h3 className="font-bold" style={{ fontWeight: 700, margin: 0 }}>Moltbot Agent</h3>
                                    <p className="text-xs text-gray-500" style={{ fontSize: '0.75rem', color: '#6b7280', margin: 0 }}>Allow delegation to autonomous browser agent</p>
                                </div>
                                <label className="relative inline-flex items-center cursor-pointer" style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', cursor: 'pointer' }}>
                                    <input
                                        type="checkbox"
                                        checked={settings.integrations.moltbot}
                                        onChange={(e) => handleChange("integrations", "moltbot", e.target.checked)}
                                        className="sr-only peer"
                                        style={{ position: 'absolute', width: '1px', height: '1px', padding: 0, margin: '-1px', overflow: 'hidden', clip: 'rect(0, 0, 0, 0)', whiteSpace: 'nowrap', border: 0 }}
                                    />
                                    <div style={{ width: '2.75rem', height: '1.5rem', background: settings.integrations.moltbot ? '#0891b2' : '#374151', borderRadius: '9999px', transition: 'all 0.2s', position: 'relative' }}>
                                        <div style={{ position: 'absolute', top: '2px', left: settings.integrations.moltbot ? 'calc(100% - 1.25rem - 2px)' : '2px', background: 'white', width: '1.25rem', height: '1.25rem', borderRadius: '50%', transition: 'all 0.2s' }}></div>
                                    </div>
                                </label>
                            </div>

                            <div className="integration-grid">
                                {[
                                    { key: "whatsapp", label: "WhatsApp", icon: MessageSquare, color: "#4ade80" },
                                    { key: "email", label: "Email", icon: Mail, color: "#60a5fa" },
                                    { key: "twitter", label: "Twitter / X", icon: Twitter, color: "#38bdf8" },
                                    { key: "linkedin", label: "LinkedIn", icon: Linkedin, color: "#2563eb" },
                                    { key: "notion", label: "Notion", icon: BookOpen, color: "#ffffff" },
                                    { key: "spotify", label: "Spotify", icon: Music, color: "#22c55e" },
                                ].map((item) => {
                                    const Icon = item.icon;
                                    const active = settings.integrations[item.key];

                                    return (
                                        <div
                                            key={item.key}
                                            className={`integration-card ${active ? "active" : ""}`}
                                        >
                                            <Icon className={`integration-icon`} style={{ color: item.color }} size={26} />
                                            <span className="integration-label">{item.label}</span>

                                            <label className="switch">
                                                <input
                                                    type="checkbox"
                                                    checked={active || false}
                                                    onChange={(e) =>
                                                        handleChange("integrations", item.key, e.target.checked)
                                                    }
                                                />
                                                <span className="slider" />
                                            </label>
                                        </div>
                                    );
                                })}
                            </div>

                        </div>
                    </div>


                    <button
                        onClick={handleSave}
                        className="save-config-btn"
                        style={{ width: '100%', padding: '1rem', background: 'rgba(22, 78, 99, 0.5)', color: '#22d3ee', fontWeight: 700, borderRadius: '0.25rem', border: '1px solid #164e63', cursor: 'pointer', transition: 'all 0.3s' }}
                    >
                        <Save className="mr-2" style={{ marginRight: '0.5rem', verticalAlign: 'middle' }} /> SAVE CONFIGURATION
                    </button>

                    {status && <p style={{ textAlign: 'center', color: '#22d3ee' }}>{status}</p>}
                </div>
            </div>
        </div>
    );
};

export default Settings;
