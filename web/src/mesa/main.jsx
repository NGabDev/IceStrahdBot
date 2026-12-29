import { createRoot } from "react-dom/client";
import "@fontsource/grenze-gotisch/latin-800.css";
import "@fontsource/grenze/latin-600.css";
import "@fontsource/grenze/latin-800.css";
import "@fontsource/cabin/latin-400.css";
import "@fontsource/cabin/latin-700.css";
import App from "./App.jsx";
import "./mesa.css";

createRoot(document.getElementById("raiz")).render(<App />);
