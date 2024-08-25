#! /bin/sh

set -eux
set -o pipefail

apk update

# install pg_dump (!16.4)
apk add --no-cache gcc g++ make libc-dev readline-dev zlib-dev curl bison flex perl binutils icu-dev linux-headers
curl -O https://ftp.postgresql.org/pub/source/v16.4/postgresql-16.4.tar.gz
tar -xzf postgresql-16.4.tar.gz
cd postgresql-16.4
./configure
make
make install
cd ..
rm -rf postgresql-16.4 postgresql-16.4.tar.gz
echo 'export PATH=$PATH:/usr/local/pgsql/bin' >> ~/.bashrc

# install gpg
apk add gnupg

apk add python3
apk add py3-pip  # separate package on edge only
pip3 install awscli

# install go-cron
apk add curl
curl -L https://github.com/ivoronin/go-cron/releases/download/v0.0.5/go-cron_0.0.5_linux_${TARGETARCH}.tar.gz -O
tar xvf go-cron_0.0.5_linux_${TARGETARCH}.tar.gz
rm go-cron_0.0.5_linux_${TARGETARCH}.tar.gz
mv go-cron /usr/local/bin/go-cron
chmod u+x /usr/local/bin/go-cron

# cleanup
rm -rf /var/cache/apk/*
