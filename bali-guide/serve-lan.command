#!/bin/bash
# Запускает сайт для этого Mac и для iPhone в той же Wi-Fi сети.
set -u

cd "$(dirname "$0")" || exit 1

IP="$(ipconfig getifaddr en0 2>/dev/null || true)"
if [ -z "$IP" ]; then
  IP="$(ipconfig getifaddr en1 2>/dev/null || true)"
fi
if [ -z "$IP" ]; then
  echo "Не удалось определить IP Wi-Fi. Подключите Mac к той же сети, что и iPhone."
  exit 1
fi

HOST_NAME="$(scutil --get LocalHostName 2>/dev/null || hostname -s)"
PORT="$(python3 - <<'PY'
import socket

for candidate in range(8001, 8021):
    sock = socket.socket()
    try:
        sock.bind(("0.0.0.0", candidate))
    except OSError:
        continue
    finally:
        sock.close()
    print(candidate)
    break
PY
)"

if [ -z "$PORT" ]; then
  echo "Не нашлось свободного порта в диапазоне 8001–8020."
  exit 1
fi

printf '\n'
printf '  На этом Mac:  http://127.0.0.1:%s/\n' "$PORT"
printf '  На iPhone:    http://%s:%s/\n' "$IP" "$PORT"
printf '  Если IP не откроется: http://%s.local:%s/\n' "$HOST_NAME" "$PORT"
printf '\n'
printf '  iPhone должен быть в той же Wi-Fi. Не закрывайте это окно.\n'
printf '  Остановить сервер: Ctrl+C.\n\n'

exec python3 -m http.server "$PORT" --bind 0.0.0.0
