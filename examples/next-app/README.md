# Example Next.js app tree

Minimal App Router page used to demonstrate `cache-ceiling-web generate`.

```sh
cd packages/web && npm install && npm run build
node dist/cli.js generate --app ../../examples/next-app --output ../../examples/pass/web-ceilings.json
```

Then compare against the API fixture:

```sh
cache-ceiling check --api examples/pass/api-ceilings.json --web examples/pass/web-ceilings.json
```
