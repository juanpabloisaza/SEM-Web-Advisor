FROM node:24-alpine AS base

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY src ./src

FROM base AS test
COPY test ./test
CMD ["npm", "test"]

FROM base AS runtime
ENV NODE_ENV=production PORT=3000
EXPOSE 3000
CMD ["node", "src/server.js"]
