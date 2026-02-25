
import React, { useState, useEffect } from "react";
import { Mic, Cpu, Plug, ArrowLeft, Save, MessageSquare, Mail, Twitter, Linkedin, BookOpen, Music } from "lucide-react";
import { Link } from "react-router-dom";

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
        setStatus("Saving...");
        try {
            const res = await fetch("http://127.0.0.1:8000/settings", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(settings)
            });
            if (res.ok) setStatus("Saved!");
            else setStatus("Error saving.");
        } catch (e) {
            setStatus("Network error.");
        }
        setTimeout(() => setStatus(""), 2000);
    };

    return (
        <div className="settings-container">
            {/* Background Video */}
            <video className="settings-bg-video" autoPlay muted loop playsInline>
                <source src="/background.mp4" type="video/mp4" />
            </video>

            {/* Overlay */}
            <div className="settings-overlay" />

            {/* Content */}
            <div className="settings-content">
                <div className="flex items-center justify-between mb-8">
                    <Link to="/" className="flex items-center text-cyan-400 hover:text-cyan-300 transition">
                        <ArrowLeft className="mr-2" /> Back to Jarvis
                    </Link>
                    <h1 className="text-3xl font-bold tracking-widest text-cyan-500">SYSTEM CONFIG</h1>
                </div>

                <div className="space-y-6">
                    {/* LLM Section */}
                    <div className="bg-gray-900/40 backdrop-blur-md border border-cyan-900/50 p-6 rounded-lg shadow-lg shadow-cyan-900/30">
                        <h2 className="text-xl flex items-center mb-4 text-cyan-400">
                            <Cpu className="mr-2" /> Neural Engine (LLM)
                        </h2>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm text-gray-400 mb-1">Model Name</label>
                                <input
                                    type="text"
                                    value={settings.llm.model}
                                    onChange={(e) => handleChange("llm", "model", e.target.value)}
                                    className="w-full bg-black border border-gray-700 p-2 rounded text-cyan-100 focus:border-cyan-500 outline-none"
                                />
                            </div>
                            <div>
                                <label className="block text-sm text-gray-400 mb-1">Temperature</label>
                                <input
                                    type="number" step="0.1" min="0" max="1"
                                    value={settings.llm.temperature}
                                    onChange={(e) => handleChange("llm", "temperature", parseFloat(e.target.value))}
                                    className="w-full bg-black border border-gray-700 p-2 rounded text-cyan-100 focus:border-cyan-500 outline-none"
                                />
                            </div>
                        </div>
                    </div>

                    {/* Integrations Section */}
                    <div className="bg-gray-900/40 backdrop-blur-md border border-cyan-900/50 p-6 rounded-lg shadow-lg shadow-cyan-900/30">
                        <h2 className="text-xl flex items-center mb-4 text-cyan-400">
                            <Plug className="mr-2" /> External Uplinks
                        </h2>
                        <div className="space-y-4">
                            <div className="flex items-center justify-between p-3 bg-black/50 rounded border border-gray-800">
                                <div>
                                    <h3 className="font-bold">Moltbot Agent</h3>
                                    <p className="text-xs text-gray-500">Allow delegation to autonomous browser agent</p>
                                </div>
                                <label className="relative inline-flex items-center cursor-pointer">
                                    <input
                                        type="checkbox"
                                        checked={settings.integrations.moltbot}
                                        onChange={(e) => handleChange("integrations", "moltbot", e.target.checked)}
                                        className="sr-only peer"
                                    />
                                    <div className="w-11 h-6 bg-gray-700 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-cyan-800 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-cyan-600"></div>
                                </label>
                            </div>

                            {settings.integrations.moltbot && (
                                <div>
                                    <label className="block text-sm text-gray-400 mb-1">Moltbot URL</label>
                                    <input
                                        type="text"
                                        value={settings.api_keys.moltbot_url}
                                        onChange={(e) => handleChange("api_keys", "moltbot_url", e.target.value)}
                                        className="w-full bg-black border border-gray-700 p-2 rounded text-cyan-100 focus:border-cyan-500 outline-none"
                                        placeholder="http://localhost:3000"
                                    />
                                </div>
                            )}

                            <div className="integration-grid">
                                {[
                                    { key: "whatsapp", label: "WhatsApp", icon: MessageSquare, color: "text-green-400" },
                                    { key: "email", label: "Email", icon: Mail, color: "text-blue-400" },
                                    { key: "twitter", label: "Twitter / X", icon: Twitter, color: "text-sky-400" },
                                    { key: "linkedin", label: "LinkedIn", icon: Linkedin, color: "text-blue-600" },
                                    { key: "notion", label: "Notion", icon: BookOpen, color: "text-white" },
                                    { key: "spotify", label: "Spotify", icon: Music, color: "text-green-500" },
                                ].map((item) => {
                                    const Icon = item.icon;
                                    const active = settings.integrations[item.key];

                                    return (
                                        <div
                                            key={item.key}
                                            className={`integration-card ${active ? "active" : ""}`}
                                        >
                                            <Icon className={`integration-icon ${item.color}`} size={26} />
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
                        className="w-full py-4 bg-cyan-900/50 hover:bg-cyan-800 text-cyan-400 font-bold rounded border border-cyan-700 flex items-center justify-center transition-all hover:shadow-[0_0_15px_rgba(6,182,212,0.5)]"
                    >
                        <Save className="mr-2" /> SAVE CONFIGURATION
                    </button>

                    {status && <p className="text-center text-cyan-400 animate-pulse">{status}</p>}
                </div>
            </div>
        </div>
    );
};

export default Settings;
