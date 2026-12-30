import "@fontsource-variable/geist";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "./index.css";
import { wakeBackend } from "./lib/api";
import { AuthProvider } from "./lib/AuthContext";
import { ResumeProvider } from "./lib/ResumeContext";

wakeBackend();

const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <AuthProvider><ResumeProvider><App /></ResumeProvider></AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
