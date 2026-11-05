# node:26-slim (the same pin as atlas-interview-starter)
FROM node:26-slim@sha256:e4db4c914bf8ad241bd24804fc25d272d89bad97e68cdc8a1414862790a02c39 AS deps
WORKDIR /app
RUN chown node:node /app
USER node
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci
COPY --chown=node:node tools/openapi/package.json tools/openapi/package-lock.json ./tools/openapi/
RUN cd tools/openapi && npm ci

# Development: the Vite dev server, with the code mounted from the host.
FROM deps AS dev
COPY --chown=node:node . .
EXPOSE 3001
CMD ["npm", "run", "dev"]

FROM deps AS build
COPY --chown=node:node . .
RUN npm run build && node scripts/render-nginx.mjs > /tmp/default.conf.template

# Runtime: static files behind nginx, as a Cloud Run service would serve them.
# nginxinc/nginx-unprivileged:1.29-alpine
FROM nginxinc/nginx-unprivileged:1.29-alpine@sha256:0c79d56aee561a1d81c63f00eee5fb5fe29279560cdc55e91425133104c7fbe6 AS runtime
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY --from=build /tmp/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
# The filesystem is read-only on Cloud Run-style containers, so rendered config and
# temp files live in /tmp.
ENV NGINX_ENVSUBST_OUTPUT_DIR=/tmp/conf.d PORT=8080 API_URL=http://api:8080
EXPOSE 8080
