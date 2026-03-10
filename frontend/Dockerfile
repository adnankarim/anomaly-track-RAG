# ── Stage 1: builder ──────────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

# Disable strict SSL for corporate proxy (Zscaler)
ENV NODE_TLS_REJECT_UNAUTHORIZED=0

COPY .npmrc ./
COPY package.json ./
RUN npm install

COPY . .
RUN npm run build

# ── Stage 2: runtime ──────────────────────────────────────────────────────
FROM node:20-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production

# Copy standalone build output
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static

EXPOSE 3000
ENV PORT 3000
ENV HOSTNAME "0.0.0.0"

CMD ["node", "server.js"]
