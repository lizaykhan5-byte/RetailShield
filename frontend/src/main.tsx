import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { applyTheme, getTheme } from "./theme";
import { installCopyGuard } from "./copyGuard";
import "./index.css";

applyTheme(getTheme()); // set light/dark before the first paint
installCopyGuard(); // block copying text from the website

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
