import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Workaround: on this Windows + Node 24 machine, `vite build` (v8.3) writes the bundle and
 * then never exits, even with no plugins. Exit explicitly once the build has finished.
 * Remove when a later Vite release fixes it.
 */
function exitAfterBuild(): Plugin {
  let failed = false;
  return {
    name: "exit-after-build",
    apply: "build",
    buildEnd(error) {
      failed = !!error;
    },
    closeBundle: {
      order: "post",
      handler() {
        setTimeout(() => process.exit(failed ? 1 : 0), 50);
      },
    },
  };
}

export default defineConfig({
  plugins: [react(), exitAfterBuild()],
  server: {
    port: 5173,
    // Forward API calls to the FastAPI service (`psx-api`). Port 8000 belongs to the HRMS
    // project on this machine, so the API uses 8010 (override with PSX_API_PORT).
    proxy: { "/api": `http://127.0.0.1:${process.env.PSX_API_PORT ?? 8010}` },
  },
  // `vite preview` reuses the proxy above. Allow Cloudflare quick-tunnel links
  // (https://<words>.trycloudflare.com) so the preview can be shared for a demo.
  preview: { allowedHosts: [".trycloudflare.com"] },
});
