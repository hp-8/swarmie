// Title and description per public page. The build writes these into each page's
// HTML (scripts/prerender.mjs); the router keeps the tab title in step.
export const SITE = 'https://swarmie.harshpatadia.com'

export const PAGES = {
  '/': {
    title: 'Swarmie: see where your startup idea could go',
    description: 'Paste a website link, a chat or a few sentences. See who would want your idea, who would buy it and what stops the rest, then try a different price or buyer. Free, no signup.',
  },
  '/new': {
    title: 'Get your startup reviewed | Swarmie',
    description: 'Paste your website link, a ChatGPT or Claude chat, or your pitch. See who would want it, who would buy it and what stops the rest. Free, no signup, about a minute.',
  },
  '/mcp': {
    title: 'Swarmie MCP: startup pitch reviews inside Claude and other AI assistants',
    description: 'Connect Swarmie to Claude, ChatGPT, Cursor or any assistant that supports remote MCP servers, and have a panel of AI reviewers read your idea. The first review is free.',
  },
  '/roasts': {
    title: 'Famous startup pitches, reviewed by an AI panel | Swarmie',
    description: 'Quibi, Juicero, WeWork, Airbnb and others, as they were pitched, put through the Swarmie panel. Unedited output.',
  },
  '/terms': { title: 'Terms | Swarmie', description: 'Terms of use for Swarmie.' },
  '/privacy': { title: 'Privacy | Swarmie', description: 'What Swarmie collects, why, and how to have it deleted.' },
}

export const pageMeta = (path) => PAGES[path] || { title: 'Swarmie', description: PAGES['/'].description }
