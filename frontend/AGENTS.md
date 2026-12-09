<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.


# AGENTS.md: guide for AI agents

Write readable and simple code, avoid writing complex short code snippets just because its the standard and more efficient, we value readability more. Use clear variable names, Break down complex logic into smaller functions to improve readability. Avoid using obscure libraries or functions that may confuse readers.

Coding style should be consistent throughout the codebase. Use comments to explain important sections of code. Avoid using magic numbers; instead, define constants with descriptive names.

Use an early return pattern to reduce nested code and improve readability. Use error handling to manage exceptions gracefully and provide meaningful error messages.

Avoid chaining too many methods together in a single line, as it can reduce readability. Instead, break them into multiple lines for clarity.

When writing functions, ensure they have a single responsibility and are not too long. If a function is doing too much, consider breaking it down into smaller helper functions.

Never crash the program without handling exceptions. Always validate inputs and handle edge cases to prevent unexpected behavior.

When working with data structures, choose the most appropriate one for the task at hand. Use lists, dictionaries, sets, and tuples appropriately based on their characteristics and performance.

Before doing the task, suggest libraries that does the exact same if there are any.


<!-- END:nextjs-agent-rules -->
