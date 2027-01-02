# A computer of somebody who plays: a desktop's libraries, a Vulkan driver that
# draws in software, and no developer tools. For upgrade-check.sh and window-check.sh.
FROM debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c
RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends mesa-vulkan-drivers \
    libvulkan1 libx11-6 libxext6 libxcursor1 libxi6 libxfixes3 libxrandr2 libxss1 libxkbcommon0 pulseaudio pulseaudio-utils \
    xvfb tigervnc-standalone-server xdotool imagemagick x11-xserver-utils procps > /dev/null
RUN useradd -m player
