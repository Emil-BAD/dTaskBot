FROM node:9.8.0

WORKDIR /frontend

COPY public/ /frontend/public
COPY src/ /frontend/src
COPY package.json /frontend/package.json

RUN npm i string-width
RUN npm install

CMD ["npm", "start"]
