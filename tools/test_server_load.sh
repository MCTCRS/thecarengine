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

echo "Resolving the official Minecraft Java 26.4 server jar..."
VERSION_URL="$(curl -fsSL https://piston-meta.mojang.com/mc/game/version_manifest_v2.json | jq -r '.versions[] | select(.id == "26.4") | .url' | head -n 1)"
test -n "$VERSION_URL"
SERVER_URL="$(curl -fsSL "$VERSION_URL" | jq -r '.downloads.server.url')"
test -n "$SERVER_URL"
curl -fsSL "$SERVER_URL" -o "$SERVER/server.jar"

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
motd=TCE 26.4 datapack validation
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
  echo "Minecraft 26.4 server did not finish startup in time."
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

if grep -Eqi "Couldn't parse|Couldn't load|Failed to load function|Failed to parse|Unknown or incomplete command|Errors in currently selected datapacks" server.log; then
  echo "Minecraft reported datapack load or command compilation errors:"
  grep -Ein "Couldn't parse|Couldn't load|Failed to load function|Failed to parse|Unknown or incomplete command|Errors in currently selected datapacks" server.log
  echo "Full Minecraft server log tail:"
  tail -n 300 server.log
  exit 1
fi

printf 'stop\n' >&3
wait "$SERVER_PID"
exec 3>&-
unset SERVER_PID
echo "Minecraft Java 26.4 loaded the TCE datapack without function/command compilation errors."
