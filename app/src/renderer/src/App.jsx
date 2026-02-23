import React, { useEffect, useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber'
import { Sphere, MeshTransmissionMaterial, Environment, ContactShadows } from '@react-three/drei'
import * as THREE from 'three'
import { HashRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { Settings as SettingsIcon } from 'lucide-react';
import BrowserShell from './components/BrowserShell';
import Settings from './components/Settings';

/* ================= SPEAK ================= */
let currentAudio = null;

const speak = async (text) => {
  if (!text || typeof text !== 'string' || text.trim() === '') {
    return;
  }
  if (currentAudio) {
    currentAudio.pause();
    currentAudio.currentTime = 0;
  }

  try {
    const res = await fetch("http://127.0.0.1:8000/tts", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ text }),
    });

    const data = await res.json();

    if (data.audio_url) {
      currentAudio = new Audio("http://127.0.0.1:8000" + data.audio_url);
      currentAudio.play();
    }
  } catch (err) {
    console.error("TTS error:", err);
  }
};

/* ================= CORE PULSE ================= */
const CorePulse = ({ targetRef }) => {
  useFrame((state) => {
    if (!targetRef.current) return;
    const t = state.clock.getElapsedTime();
    const scale = 1 + Math.sin(t * 2) * 0.08;
    targetRef.current.scale.set(scale, scale, scale);
  });
  return null;
};

/* ================= ENERGY WAVES ================= */
const EnergyWaves = () => {
  const waves = useRef([]);

  useFrame((state) => {
    const t = state.clock.getElapsedTime();

    waves.current.forEach((wave, i) => {
      if (!wave) return;

      const offset = i * 0.6;
      const cycle = (t + offset) % 4;

      const scale = 1.2 + cycle * 1.5;
      wave.scale.set(scale, scale, scale);

      const opacity = 1 - cycle / 4;
      wave.material.opacity = opacity * 0.25;
    });
  });

  return (
    <>
      {[0, 1].map((i) => (
        <mesh key={i} ref={(el) => (waves.current[i] = el)}>
          <sphereGeometry args={[1.05, 32, 32]} />
          <meshBasicMaterial
            color="#6cf0ff"
            transparent
            opacity={0.15}
            side={THREE.BackSide}
          />
        </mesh>
      ))}
    </>
  );
};

/* ================= JARVIS ORB ================= */
const JarvisOrb = () => {
  const groupRef = useRef();
  const innerRef = useRef();
  const eyesRef = useRef();

  const gradientTexture = useMemo(() => {
    const size = 128;
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;

    const ctx = canvas.getContext("2d");

    const gradient = ctx.createRadialGradient(
      size / 2,
      size / 2,
      5,
      size / 2,
      size / 2,
      size / 2
    );

    gradient.addColorStop(0, "#ffffff");
    gradient.addColorStop(0.25, "#6cf0ff");
    gradient.addColorStop(0.6, "#3570ff");
    gradient.addColorStop(1, "#000022");

    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, size, size);

    const texture = new THREE.CanvasTexture(canvas);
    texture.minFilter = THREE.LinearFilter;
    texture.magFilter = THREE.LinearFilter;
    texture.generateMipmaps = false;
    texture.needsUpdate = true;

    return texture;
  }, []);

  /* ===== Mouse tracking logic ===== */
  useFrame((state) => {
    if (!groupRef.current || !innerRef.current || !eyesRef.current) return;

    const { x, y } = state.mouse;

    const targetX = -y * 0.5;
    const targetY = x * 0.5;

    groupRef.current.rotation.x = THREE.MathUtils.lerp(
      groupRef.current.rotation.x,
      targetX,
      0.05
    );

    groupRef.current.rotation.y = THREE.MathUtils.lerp(
      groupRef.current.rotation.y,
      targetY,
      0.05
    );

    innerRef.current.position.x = THREE.MathUtils.lerp(
      innerRef.current.position.x,
      x * 0.2,
      0.1
    );

    innerRef.current.position.y = THREE.MathUtils.lerp(
      innerRef.current.position.y,
      y * 0.2,
      0.1
    );

    eyesRef.current.position.x = THREE.MathUtils.lerp(
      eyesRef.current.position.x,
      x * 0.15,
      0.1
    );

    eyesRef.current.position.y = THREE.MathUtils.lerp(
      eyesRef.current.position.y,
      y * 0.15,
      0.1
    );
  });

  return (
    <group ref={groupRef}>
      <Sphere args={[1, 64, 64]}>
        <MeshTransmissionMaterial
          backside
          samples={16}
          thickness={1.5}
          chromaticAberration={0.05}
          anisotropy={0.3}
          distortion={0.5}
          distortionScale={0.5}
          temporalDistortion={0.1}
          ior={1.2}
          color="#ffffff"
          roughness={0}
          transmission={1}
        />
      </Sphere>

      <Sphere ref={innerRef} args={[0.8, 32, 32]} position={[0, 0, -0.1]}>
        <meshBasicMaterial map={gradientTexture} transparent />
      </Sphere>

      <CorePulse targetRef={innerRef} />
      <EnergyWaves />

      <group ref={eyesRef} position={[0, 0, 0.7]}>
        <mesh position={[-0.2, 0, 0]}>
          <capsuleGeometry args={[0.06, 0.12, 4, 8]} />
          <meshBasicMaterial color="white" />
        </mesh>
        <mesh position={[0.2, 0, 0]}>
          <capsuleGeometry args={[0.06, 0.12, 4, 8]} />
          <meshBasicMaterial color="white" />
        </mesh>
      </group>
    </group>
  );
};

/* ================= MAIN APP ================= */
function MainInterface() {
  const audioContextRef = useRef(null);
  const ws = useRef(null);

  useEffect(() => {
    const connectWS = () => {
      ws.current = new WebSocket("ws://127.0.0.1:8000/ws/default_user");

      ws.current.onmessage = async (event) => {
        const message = JSON.parse(event.data);
        console.log("JARVIS Brain Update:", message);

        if (message.type === "browser_command") {
          const { action, url } = message.data;
          console.log(`Processing Browser Command: ${action} to ${url}`);
          if (action === "open") {
            try {
              console.log("Invoking open-browser via Electron...");
              await window.electron.invoke("open-browser", url);
            } catch (err) {
              console.error("Failed to open browser window via Electron:", err);
            }
          }
        }

        if (message.type === "browser_action") {
          const { type, url, target, text, direction } = message.data;
          console.log(`Relaying Browser Action: ${type}`, message.data);

          if (type === "navigate") {
            window.electron.send("browser-navigate", url);
          } else if (type === "click") {
            window.electron.send("browser-click", { target });
          } else if (type === "type") {
            window.electron.send("browser-type", { target, text });
          } else if (type === "scroll") {
            window.electron.send("browser-scroll", { direction });
          }
        }

        if (message.type === "progress") {
          console.log("Progress:", message.thought);
          if (message.thought) {
            window.electron.send("browser-thought", message.thought);
          }
        }

        if (message.type === "response") {
          speak(message.data);
        }

        if (message.type === "screenshot_request") {
          console.log("Brain requested a screenshot of the Browser Shell...");
          try {
            const base64Image = await window.electron.invoke("get-browser-screenshot");
            if (base64Image && ws.current && ws.current.readyState === WebSocket.OPEN) {
              ws.current.send(JSON.stringify({
                type: "screenshot_response",
                image: base64Image
              }));
              console.log("Screenshot sent to brain.");
            }
          } catch (err) {
            console.error("Failed to capture/send screenshot:", err);
          }
        }

        if (message.type === "metadata_request") {
          console.log("Brain requested DOM metadata of the Browser Shell...");
          try {
            const metadata = await window.electron.invoke("get-browser-metadata");
            if (metadata && ws.current && ws.current.readyState === WebSocket.OPEN) {
              ws.current.send(JSON.stringify({
                type: "metadata_response",
                metadata: metadata
              }));
              console.log("Metadata sent to brain.");
            }
          } catch (err) {
            console.error("Failed to capture/send metadata:", err);
          }
        }
      };

      ws.current.onclose = () => {
        console.warn("WS closed, retrying in 3s...");
        setTimeout(connectWS, 3000);
      };
    };

    connectWS();
    return () => {
      if (ws.current) ws.current.close();
    };
  }, []);

  const fetchResponse = (userQuery) => {
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ query: userQuery, history: [] }));
    } else {
      console.warn("Reconnecting to brain...");
    }
  };

  useEffect(() => {
    let recognitionInstance = null;

    const startAudio = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
        try {
          await audioContextRef.current.audioWorklet.addModule(`/audioProcessor.js?t=${Date.now()}`);
        } catch (e) {
          console.error("Failed to load audioProcessor.js", e);
          return;
        }

        const source = audioContextRef.current.createMediaStreamSource(stream);
        const worklet = new AudioWorkletNode(audioContextRef.current, "audio-processor");

        // Audio processing removed as it is no longer shown in UI

        source.connect(worklet);
      } catch (err) {
        console.error("Error starting audio:", err);
      }
    };

    const startSpeechRecognition = () => {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) return null;

      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = false;
      recognition.lang = 'en-US';

      recognition.onresult = (event) => {
        const latestResult = event.results[event.results.length - 1];
        const transcript = latestResult[0].transcript;
        if (latestResult.isFinal) {
          console.log("User said:", transcript);
          fetchResponse(transcript);
        }
      };

      recognition.onend = () => {
        if (audioContextRef.current) {
          try { recognition.start(); } catch (e) { }
        }
      };

      recognition.start();
      return recognition;
    };

    startAudio();
    recognitionInstance = startSpeechRecognition();

    return () => {
      if (recognitionInstance) {
        recognitionInstance.onend = null;
        recognitionInstance.stop();
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
        audioContextRef.current = null;
      }
    };
  }, []);

  return (
    <div style={{ width: '100vw', height: '100vh', background: '#050505', position: 'relative' }}>
      <div className="overlay" style={{ position: 'absolute', inset: 0, background: 'radial-gradient(circle at center, rgba(0, 0, 0, 0.1), rgba(0, 0, 0, 0.5))', backdropFilter: 'blur(2px)', pointerEvents: 'none' }} />

      <Canvas dpr={[1, 1.5]} camera={{ position: [0, 0, 4], fov: 50 }}>
        <ambientLight intensity={0.5} />
        <spotLight position={[10, 10, 10]} angle={0.15} penumbra={1} />
        <JarvisOrb />
        <pointLight position={[-10, -10, -10]} intensity={0.5} color="#6cf0ff" />
        <Environment preset="city" />
        <ContactShadows position={[0, -1.5, 0]} opacity={0.75} scale={10} blur={2.5} far={4} />
      </Canvas>

      <div className="content" style={{ position: 'absolute', inset: 0, zIndex: 10, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '30px', pointerEvents: 'none' }}>

        <form className="input-form" style={{ position: 'absolute', bottom: 40, display: 'flex', gap: '10px', pointerEvents: 'auto' }}
          onSubmit={(e) => {
            e.preventDefault();
            const input = e.target.elements.query.value;
            if (input) fetchResponse(input);
            e.target.elements.query.value = "";
          }}>
          <input name="query" type="text" placeholder="Type a command..." className="command-input" style={{ padding: '12px 15px', width: '320px', borderRadius: '10px', border: 'none', outline: 'none', fontSize: '1rem', background: 'rgba(255,255,255,0.9)', color: 'black' }} />
          <button type="submit" className="send-btn" style={{ padding: '12px 22px', borderRadius: '10px', border: 'none', color: 'black', fontWeight: 'bold', cursor: 'pointer', background: 'white' }}>Send</button>
        </form>

        {/* Settings Button */}
        <Link to="/settings" className="settings-btn" style={{ position: 'absolute', bottom: '100px', right: '40px', display: 'flex', alignItems: 'center', gap: '8px', padding: '12px 20px', borderRadius: '12px', background: 'rgba(6, 182, 212, 0.15)', border: '1px solid rgba(6, 182, 212, 0.4)', color: 'rgb(6, 182, 212)', fontWeight: 600, textDecoration: 'none', backdropFilter: 'blur(10px)', pointerEvents: 'auto' }}>
          <SettingsIcon size={20} />
          <span>Settings</span>
        </Link>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<MainInterface />} />
        <Route path="/browser" element={<BrowserShell />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </Router>
  );
}

console.log('Jarvis UI Mounted');
