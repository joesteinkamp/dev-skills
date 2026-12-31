# dev-skills-mcp

MCP server for the [Dev Skills Collection](https://github.com/joesteinkamp/dev-skills): search, read and analyze curated software-development agent skills from any AI tool.

Setup and tool docs are in the [main README](https://github.com/joesteinkamp/dev-skills#mcp-server).

## Development

```bash
npm install
npm test        # builds, then tests against this checkout
```

Data is read from GitHub (`main`) and cached for an hour. Set `DEV_SKILLS_DIR` to a local clone to read from disk instead.

## Publishing

```bash
npm version patch   # skip for the first release
npm publish
```
