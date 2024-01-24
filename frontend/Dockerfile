FROM node:20.5.1

WORKDIR /frontend

COPY package.json /frontend
RUN npm install

COPY / /frontend

CMD ["npm", "build"]
CMD ["npm", "start"]
