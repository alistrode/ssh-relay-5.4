"use strict";
// Remove the Windows background services created by install-services.cjs.
// The desktop owner keeps the private profile; only service registration is
// removed, and no pairing data is deleted.
const path = require("node:path"),
  fs = require("node:fs"),
  os = require("node:os"),
  cp = require("node:child_process");
const args = process.argv.slice(2);
const index = args.indexOf("--profile-dir");
const profile = path.resolve(index >= 0 && args[index + 1] ? args[index + 1] : path.join(os.homedir(), ".ssh-relay-pro"));
if (process.platform !== "win32") throw Error("Service removal is Windows-only");
const stage = path.join(profile, "services");
const hosts = ["near", "far"]
  .map(role => path.join(stage, "SSHRelayPro-" + role + ".exe"))
  .filter(file => fs.existsSync(file));
if (!hosts.length) {
  console.log("No installed SSH Relay Pro services were found at " + stage);
  process.exit(0);
}
const lines = ["$ErrorActionPreference='Stop';"];
for (const role of ["near", "far"])
  lines.push(
    "$s=Get-Service -Name 'SSHRelayPro-" + role + "' -ErrorAction SilentlyContinue;" +
    "if($s){Stop-Service -Name $s.Name -Force -ErrorAction SilentlyContinue;Set-Service -Name $s.Name -StartupType Manual}",
  );
for (const host of hosts) lines.push("& " + "'" + host.replace(/'/g, "''") + "' uninstall | Out-Host");
lines.push("'DONE'");
const body = lines.join("\n");
const encoded = Buffer.from(body, "utf16le").toString("base64");
const script =
  "$ErrorActionPreference='Stop';$p=Start-Process powershell.exe -Verb RunAs -Wait -PassThru " +
  "-ArgumentList @('-NoProfile','-NonInteractive','-EncodedCommand','" + encoded + "');exit $p.ExitCode";
const result = cp.spawnSync("powershell.exe",
  ["-NoProfile", "-NonInteractive", "-EncodedCommand", Buffer.from(script, "utf16le").toString("base64")],
  { encoding: "utf8", windowsHide: true, timeout: 120000 });
if (result.status !== 0) {
  console.error("Service removal was not authorized or failed."
    + (result.stderr ? " " + result.stderr.trim() : ""));
  process.exitCode = 1;
} else {
  console.log("SSH Relay Pro services removed. Private profile kept at " + profile);
}
