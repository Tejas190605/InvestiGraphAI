FROM node:22-alpine

WORKDIR /app

COPY package.json ./
RUN corepack enable && pnpm install --frozen-lockfile=false

COPY . ./

EXPOSE 3000

CMD ["pnpm", "dev", "--hostname", "0.0.0.0"]
