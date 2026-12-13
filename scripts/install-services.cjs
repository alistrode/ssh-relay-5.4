"use strict";
// One-click background service installation for the packaged application.
// Reuses src/pro/autostart.cjs so elevation, ACL and WinSW handling stay in one
// place; nothing here re-implements Windows service logic.
const path = require("node:path"),
  fs = require("node:fs"),
  os = require("node:os");
const args = process.argv.slice(2);
const value = name => {
  const index = args.indexOf(name);
  return index >= 0 && args[index + 1] ? args[index + 1] : null;
};
const appRoot = path.resolve(__dirname, "..");
const root = path.resolve(appRoot, "..", "..");
const executable = path.join(root, "SSHRelayPro.exe");
const profile = path.resolve(value("--profile-dir") || path.join(os.homedir(), ".ssh-relay-pro"));
if (!fs.existsSync(executable))
  throw Error("Bundled runtime is missing: " + executable);
if (!fs.existsSync(path.join(appRoot, "vendor/WinSW-x64.exe")))
  throw Error("Bundled service host is missing; extract the complete package again");
if (process.platform !== "win32") throw Error("Service installation is Windows-only");
(async () => {
  const autostart = require(path.join(appRoot, "src/pro/autostart.cjs"));
  console.log("Installing SSH Relay Pro background services (one UAC confirmation)...");
  const status = await autostart.apply(
    { executable, appRoot, profile, development: false },
    { enabled: true, mode: "boot" },
  );
  console.log(JSON.stringify({ servicesInstalled: status.bootInstalled, servicesRunning: status.servicesRunning, profile }, null, 2));
  if (!status.bootInstalled) {
    console.error("Background services were not marked automatic.");
    process.exitCode = 1;
  }
})().catch(error => {
  console.error("Service installation failed: " + error.message);
  process.exitCode = 1;
});
