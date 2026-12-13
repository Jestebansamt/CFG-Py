import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import "@xyflow/react/dist/style.css";
import "./index.css";

import { MotionConfig } from "framer-motion";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App.tsx";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* Respeta la preferencia del sistema de reducir animaciones. */}
    <MotionConfig reducedMotion="user" transition={{ duration: 0.3, ease: "easeOut" }}>
      <App />
    </MotionConfig>
  </StrictMode>,
);
