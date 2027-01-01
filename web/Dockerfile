FROM node:24-alpine AS build
WORKDIR /src/web
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/src ./src
COPY web/index.html web/tsconfig.json web/vite.config.ts ./
COPY assets /src/assets
COPY csucampuscraft-user/src/main/resources/static/css/fonts /src/csucampuscraft-user/src/main/resources/static/css/fonts
ARG CRAFT_BASE=/
RUN npm run build

FROM nginx:alpine
COPY web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/web/dist /usr/share/nginx/html

ARG REVISION=local
LABEL org.opencontainers.image.revision=$REVISION
RUN echo "$REVISION" > /usr/share/nginx/html/revision.txt
