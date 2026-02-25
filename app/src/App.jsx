// import { useEffect, useState, useRef } from "react";
// import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
// import { Settings as SettingsIcon } from "lucide-react";
// import Settings from "./components/Settings";
// import "./index.css";

// function ChatInterface() {
//   const [greetMsg, setGreetMsg] = useState("");
//   const [volume, setVolume] = useState(0);
//   const audioContextRef = useRef(null);

//   const fetchResponse = async (userQuery) => {
//     setGreetMsg("Thinking...");
//     try {
//       const response = await fetch("http://127.0.0.1:8000/chat", {
//         method: "POST",
//         headers: {
//           "Content-Type": "application/json",
//         },
//         body: JSON.stringify({
//           query: userQuery
//         }),
//       });
//       const data = await response.json();
//       console.log(data);

//       let backendResponse = data.final_state?.response;

//       // Fallback to history if response is null (due to cleanup)
//       if (!backendResponse && data.final_state?.chat_history) {
//         const history = data.final_state.chat_history;
//         const lastMsg = history[history.length - 1];
//         if (lastMsg.role === 'assistant') {
//           backendResponse = lastMsg.content;
//         }
//       }

//       setGreetMsg(backendResponse || "Done (No response text)");

//     } catch (err) {
//       console.error(err);
//       setGreetMsg("ERROR WITH PYTHON BACKEND");
//     }
//   };

//   useEffect(() => {
//     let frameId;
//     let recognitionInstance = null;

//     const startAudio = async () => {
//       try {
//         const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

//         audioContextRef.current = new AudioContext();
//         try {
//           await audioContextRef.current.audioWorklet.addModule(`/audioProcessor.js?t=${Date.now()}`);
//         } catch (e) {
//           console.error("Failed to load audioProcessor.js", e);
//           throw new Error("Failed to load audio processor worklet");
//         }

//         const source = audioContextRef.current.createMediaStreamSource(stream);

//         const worklet = new AudioWorkletNode(audioContextRef.current, "audio-processor");

//         let lastUpdate = 0;
//         worklet.port.onmessage = (e) => {
//           const audio = e.data;
//           const now = Date.now();
//           if (now - lastUpdate > 50) {
//             let sum = 0;
//             for (let i = 0; i < audio.length; i++) {
//               sum += audio[i] * audio[i];
//             }
//             const rms = Math.sqrt(sum / audio.length);
//             setVolume(Math.min(rms * 5, 1));
//             lastUpdate = now;
//           }
//         };

//         source.connect(worklet);
//       } catch (err) {
//         console.error("Error starting audio:", err);
//       }
//     };

//     const startSpeechRecognition = () => {
//       const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
//       if (!SpeechRecognition) {
//         console.warn("Speech Recognition not supported in this browser.");
//         return null;
//       }

//       const recognition = new SpeechRecognition();
//       recognition.continuous = true;
//       recognition.interimResults = false;
//       recognition.lang = 'en-US';

//       recognition.onresult = (event) => {
//         const latestResult = event.results[event.results.length - 1];
//         const transcript = latestResult[0].transcript;

//         if (latestResult.isFinal) {
//           console.log("User said:", transcript);
//           fetchResponse(transcript);
//         }
//       };

//       recognition.onerror = (event) => {
//         console.error("Speech recognition error", event.error);
//         if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
//           // Don't restart if permission denied
//         }
//       };

//       recognition.onend = () => {
//         if (audioContextRef.current) {
//           console.log("Speech recognition ended, restarting...");
//           try {
//             recognition.start();
//           } catch (e) {
//             console.error("Failed to restart recognition:", e);
//           }
//         }
//       };

//       recognition.start();
//       return recognition;
//     };

//     startAudio();
//     recognitionInstance = startSpeechRecognition();

//     return () => {
//       if (recognitionInstance) {
//         recognitionInstance.onend = null;
//         recognitionInstance.stop();
//       }
//       if (audioContextRef.current) {
//         audioContextRef.current.close();
//         audioContextRef.current = null;
//       }
//     };
//   }, []);

//   return (
//     <div className="app relative text-center">
//       <video className="bg-video" autoPlay muted loop playsInline>
//         <source src="/background.mp4" type="video/mp4" />
//       </video>

//       <div className="overlay" />

//       <div className="content">
//         {/* Assistant response */}
//         <div className="response-card">
//           {greetMsg || "Say something..."}
//         </div>

//         {/* Mic visualizer */}
//         <div className="mic-container">
//           <div className="mic-bar">
//             <div
//               className="mic-level"
//               style={{ width: `${volume * 100}%` }}
//             />
//           </div>
//           <span className="mic-label">Listening</span>
//         </div>

//         {/* Input box */}
//         <form
//           className="input-form"
//           onSubmit={(e) => {
//             e.preventDefault();
//             const input = e.target.elements.query.value;
//             if (input) fetchResponse(input);
//             e.target.elements.query.value = "";
//           }}
//         >
//           <input
//             name="query"
//             type="text"
//             placeholder="Type a command..."
//             className="command-input"
//           />
//           <button type="submit" className="send-btn">
//             Send
//           </button>
//         </form>

//         {/* Settings Button */}
//         <Link to="/settings" className="settings-btn">
//           <SettingsIcon size={20} />
//           <span>Settings</span>
//         </Link>
//       </div>
//     </div>
//   );
// }

// function App() {
//   return (
//     <BrowserRouter>
//       <Routes>
//         <Route path="/" element={<ChatInterface />} />
//         <Route path="/settings" element={<Settings />} />
//       </Routes>
//     </BrowserRouter>
//   );
// }

// export default App;





import React, { useRef, useMemo, useState, useEffect } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { Sphere, MeshTransmissionMaterial, Environment, ContactShadows } from '@react-three/drei'
import * as THREE from 'three'

/* ================= SPEAK ================= */
const speak = async (text) => {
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
      const audio = new Audio("http://127.0.0.1:8000" + data.audio_url);
      audio.play();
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

    // eye movement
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
export default function App() {
  const [greetMsg, setGreetMsg] = useState("");
  const [volume, setVolume] = useState(0);
  const audioContextRef = useRef(null);

  const fetchResponse = async (userQuery) => {
    setGreetMsg("Thinking...");
    try {
      const response = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query: userQuery
        }),
      });
      const data = await response.json();
      console.log(data);

      let backendResponse = data.final_state?.response;

      // Fallback to history if response is null (due to cleanup)
      if (!backendResponse && data.final_state?.chat_history) {
        const history = data.final_state.chat_history;
        const lastMsg = history[history.length - 1];
        if (lastMsg.role === 'assistant') {
          backendResponse = lastMsg.content;
        }
      }

      setGreetMsg(backendResponse || "Done (No response text)");
      if (backendResponse) {
        speak(backendResponse)
      }

    } catch (err) {
      console.error(err);
      setGreetMsg("ERROR WITH PYTHON BACKEND");
    }
  };

  useEffect(() => {
    let frameId;
    let recognitionInstance = null;

    const startAudio = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

        audioContextRef.current = new AudioContext();
        try {
          await audioContextRef.current.audioWorklet.addModule(`/audioProcessor.js?t=${Date.now()}`);
        } catch (e) {
          console.error("Failed to load audioProcessor.js", e);
          throw new Error("Failed to load audio processor worklet");
        }

        const source = audioContextRef.current.createMediaStreamSource(stream);

        const worklet = new AudioWorkletNode(audioContextRef.current, "audio-processor");

        let lastUpdate = 0;
        worklet.port.onmessage = (e) => {
          const audio = e.data;
          const now = Date.now();
          if (now - lastUpdate > 50) {
            let sum = 0;
            for (let i = 0; i < audio.length; i++) {
              sum += audio[i] * audio[i];
            }
            const rms = Math.sqrt(sum / audio.length);
            setVolume(Math.min(rms * 5, 1));
            lastUpdate = now;
          }
        };

        source.connect(worklet);
      } catch (err) {
        console.error("Error starting audio:", err);
      }
    };

    const startSpeechRecognition = () => {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        console.warn("Speech Recognition not supported in this browser.");
        return null;
      }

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

      recognition.onerror = (event) => {
        console.error("Speech recognition error", event.error);
        if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
          // Don't restart if permission denied
        }
      };

      recognition.onend = () => {
        if (audioContextRef.current) {
          console.log("Speech recognition ended, restarting...");
          try {
            recognition.start();
          } catch (e) {
            console.error("Failed to restart recognition:", e);
          }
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
      <Canvas
        dpr={[1, 1.5]}
        camera={{ position: [0, 0, 4], fov: 50 }}
      >
        <ambientLight intensity={0.5} />
        <spotLight position={[10, 10, 10]} angle={0.15} penumbra={1} />

        <JarvisOrb />

        <Environment preset="city" />
        <ContactShadows position={[0, -1.5, 0]} opacity={0.75} scale={10} blur={2.5} far={4} />
      </Canvas>

      <div style={{ position: 'absolute', bottom: 20, width: '100%', textAlign: 'center' }}>
        <form
          className="input-form"
          style={{ position: 'absolute', bottom: 20, left: '50%', transform: 'translateX(-50%)' }}
          onSubmit={(e) => {
            e.preventDefault();
            const input = e.target.elements.query.value;
            if (input) fetchResponse(input); e.target.elements.query.value = "";
          }} >
          <input name="query" type="text" placeholder="Type a command..." className="command-input" />
          <button type="submit" className="send-btn"> Send </button>
        </form>
      </div>
    </div>
  );
}
