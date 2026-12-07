import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";
import { createHttpWorkspaceService } from "./services/httpWorkspaceService";
import { fixtureWorkspaceService } from "./services/fixtureWorkspaceService";
import { createLibrarianService } from "./services/librarianService";

const mode = import.meta.env.VITE_DATA_SOURCE ?? "http";
if (mode !== "http" && mode !== "fixtures") throw new Error("VITE_DATA_SOURCE must be http or fixtures");
const service = mode === "http"
  ? createHttpWorkspaceService({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "/api/v1" })
  : fixtureWorkspaceService;

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App service={service} dataSource={mode} librarianService={mode === "http"
      ? createLibrarianService({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "/api/v1" }) : undefined} />
  </StrictMode>,
);
