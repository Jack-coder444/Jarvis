FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates chromium dbus-x11 fonts-liberation fonts-noto-color-emoji \
    novnc websockify x11vnc xfce4 xfce4-terminal xvfb \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 --shell /bin/bash jarvis \
    && mkdir -p /config && chown -R jarvis:jarvis /config
COPY start.sh /usr/local/bin/jarvis-desktop-start
RUN chmod 0755 /usr/local/bin/jarvis-desktop-start
USER jarvis
ENV HOME=/home/jarvis DISPLAY=:1
EXPOSE 6080 9222
ENTRYPOINT ["/usr/local/bin/jarvis-desktop-start"]
