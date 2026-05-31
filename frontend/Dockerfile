# syntax=docker/dockerfile:1

FROM node:20-alpine AS deps

WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

FROM node:20-alpine AS builder

WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY frontend/ ./

ENV NEXT_TELEMETRY_DISABLED=1

RUN npm run build

FROM node:20-alpine AS runtime

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

RUN addgroup --system --gid 10001 nodegrp \
    && adduser --system --uid 10001 --ingroup nodegrp nodeusr

WORKDIR /app

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nodeusr:nodegrp /app/.next/standalone ./
COPY --from=builder --chown=nodeusr:nodegrp /app/.next/static ./.next/static

USER nodeusr

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD wget -qO- http://127.0.0.1:3000/ || exit 1

CMD ["node", "server.js"]
