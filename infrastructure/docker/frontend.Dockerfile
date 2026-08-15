# Shared Next.js image for apps/web (public globe) and apps/admin (dashboard).
# The app to build is selected with the APP_DIR build argument.
#
# Build context: repository root.

ARG APP_DIR=apps/web

FROM node:26-alpine AS deps
ARG APP_DIR
WORKDIR /build

COPY ${APP_DIR}/package.json ${APP_DIR}/package-lock.json* ./
# `npm ci` when a lockfile exists (reproducible), `npm install` otherwise.
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi


FROM node:26-alpine AS builder
ARG APP_DIR
# NEXT_PUBLIC_* values are inlined at build time, so they must be present here.
ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
ARG NEXT_PUBLIC_WS_URL=ws://localhost:8000/api/v1/live
ARG NEXT_PUBLIC_CESIUM_ION_TOKEN=

ENV NEXT_PUBLIC_API_BASE_URL=${NEXT_PUBLIC_API_BASE_URL} \
    NEXT_PUBLIC_WS_URL=${NEXT_PUBLIC_WS_URL} \
    NEXT_PUBLIC_CESIUM_ION_TOKEN=${NEXT_PUBLIC_CESIUM_ION_TOKEN} \
    NEXT_TELEMETRY_DISABLED=1

WORKDIR /build
COPY --from=deps /build/node_modules ./node_modules
COPY ${APP_DIR}/ ./

RUN npm run build


FROM node:26-alpine AS runtime
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    # Next's standalone server binds to $HOSTNAME, which Docker sets to the
    # container's own hostname -- that resolves to a single container IP, so
    # neither the healthcheck nor a sidecar could reach it on loopback.
    HOSTNAME=0.0.0.0

WORKDIR /app

# Next.js standalone output ships only the files the server actually needs.
COPY --from=builder /build/public ./public
COPY --from=builder /build/.next/standalone ./
COPY --from=builder /build/.next/static ./.next/static

# node:alpine already provides an unprivileged `node` user.
USER node

EXPOSE 3000

# 127.0.0.1, not localhost: inside the container localhost resolves to ::1
# first, but the Next standalone server listens on IPv4 only.
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD node -e "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"

CMD ["node", "server.js"]
