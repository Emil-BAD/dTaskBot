#!/bin/bash

set -eux
set -o pipefail

apt-get update
apt-get install -y gnupg python3-full python3-pip curl

python3 -m pip install awscli

# install go-cron
curl -L https://github.com/ivoronin/go-cron/releases/download/v0.0.5/go-cron_0.0.5_linux_${TARGETARCH}.tar.gz -o go-cron_0.0.5_linux_${TARGETARCH}.tar.gz
tar xvf go-cron_0.0.5_linux_${TARGETARCH}.tar.gz
rm go-cron_0.0.5_linux_${TARGETARCH}.tar.gz
mv go-cron /usr/local/bin/go-cron

chmod u+x /usr/local/bin/go-cron
apt-get remove -y curl

apt-get autoremove -y
apt-get clean
rm -rf /var/lib/apt/lists/*
