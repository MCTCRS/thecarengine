#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
SERVER="$TMP/server"
mkdir -p "$SERVER/world/datapacks/thecarengine"
cleanup() {
  if [[ -n "${SERVER_PID:-}" ]] && kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  rm -rf "$TMP"
}
trap cleanup EXIT

VERSION_ID="$(tr -d '[:space:]' < "$ROOT/.minecraft-version")"
echo "Checking target Minecraft Java version: $VERSION_ID"
MANIFEST="$(curl -fsSL https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)"
LATEST_RELEASE="$(jq -r '.latest.release // empty' <<< "$MANIFEST")"
if [[ -z "$LATEST_RELEASE" ]]; then
  echo "Could not resolve the latest stable Minecraft Java release from Mojang."
  exit 1
fi
if [[ "$VERSION_ID" != "$LATEST_RELEASE" ]]; then
  echo "The datapack target ($VERSION_ID) is behind Mojang's latest stable release ($LATEST_RELEASE)."
  echo "Update .minecraft-version, pack formats, and compatibility before merging."
  exit 1
fi

VERSION_URL="$(jq -r --arg id "$VERSION_ID" '.versions[] | select(.id == $id) | .url' <<< "$MANIFEST" | head -n 1)"
if [[ -z "$VERSION_URL" || "$VERSION_URL" == "null" ]]; then
  echo "Minecraft $VERSION_ID was not found in Mojang's official version manifest."
  exit 1
fi
VERSION_META="$(curl -fsSL "$VERSION_URL")"
SERVER_URL="$(jq -r '.downloads.server.url // empty' <<< "$VERSION_META")"
SERVER_SHA1="$(jq -r '.downloads.server.sha1 // empty' <<< "$VERSION_META")"
if [[ -z "$SERVER_URL" || -z "$SERVER_SHA1" ]]; then
  echo "Mojang's version metadata does not contain a server download and SHA-1 checksum."
  exit 1
fi

echo "Downloading the official Minecraft Java $VERSION_ID dedicated server..."
curl -fsSL "$SERVER_URL" -o "$SERVER/server.jar"
printf '%s  %s\n' "$SERVER_SHA1" "$SERVER/server.jar" | sha1sum --check --status

JAVA_MAJOR="$(java -XshowSettings:properties -version 2>&1 | awk '/java.specification.version =/ {print $3; exit}')"
if [[ "$JAVA_MAJOR" != "25" ]]; then
  echo "Minecraft Java $VERSION_ID must be tested with Java 25; found Java $JAVA_MAJOR."
  exit 1
fi

cp "$ROOT/pack.mcmeta" "$SERVER/world/datapacks/thecarengine/"
cp -R "$ROOT/data" "$SERVER/world/datapacks/thecarengine/"
printf 'eula=true\n' > "$SERVER/eula.txt"
cat > "$SERVER/server.properties" <<'PROPERTIES'
level-name=world
server-port=25565
server-ip=127.0.0.1
online-mode=false
spawn-protection=0
max-tick-time=-1
view-distance=2
simulation-distance=2
motd=TCE datapack validation
PROPERTIES

mkfifo "$SERVER/console.in"
cd "$SERVER"
java -Xms512M -Xmx1G -jar server.jar nogui < console.in > server.log 2>&1 &
SERVER_PID=$!
exec 3>console.in

READY=0
for _ in $(seq 1 90); do
  if grep -q 'Done (' server.log; then
    READY=1
    break
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "Minecraft server exited before finishing startup."
    cat server.log
    exit 1
  fi
  sleep 2
done

if [[ "$READY" -ne 1 ]]; then
  echo "Minecraft $VERSION_ID server did not finish startup in time."
  tail -n 200 server.log
  exit 1
fi

printf 'datapack list\n' >&3
sleep 2
if ! grep -Eqi 'file/thecarengine|thecarengine' server.log; then
  echo "The Car Engine datapack was not reported as enabled."
  tail -n 200 server.log
  exit 1
fi

ERROR_PATTERN="Couldn't parse|Couldn't load|Failed to load|Failed to parse|Unknown or incomplete command|Errors in currently selected datapacks|\\[.*ERROR\\]"
if grep -Eqi "$ERROR_PATTERN" server.log; then
  echo "Minecraft reported datapack load, registry, or command compilation errors:"
  grep -Ein "$ERROR_PATTERN" server.log || true
  tail -n 300 server.log
  exit 1
fi

printf 'stop\n' >&3
wait "$SERVER_PID"
exec 3>&-
unset SERVER_PID
echo "Minecraft Java $VERSION_ID loaded and enabled The Car Engine without datapack, registry, or function compilation errors."
