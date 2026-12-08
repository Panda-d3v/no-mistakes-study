# Commit messages

- Use Conventional Commits: `<type>(<optional scope>): <imperative summary>`.
- Use `feat` for new functionality, `fix` for bug fixes, and `docs` for documentation or research notes. Other appropriate types include `refactor`, `test`, `perf`, `build`, `ci`, and `chore`.
- Choose a useful component scope when it adds clarity, such as `runtime`, `readme`, `results`, or `research`.
- Keep the subject concise, preferably within 72 characters. Describe the concrete change rather than saying only "update files".
- For nontrivial changes, use the body to explain the reason and relevant validation. Mention modified file paths when useful; do not automatically repeat the full file list.
- Commit only changes belonging to the current task. Keep runtime binaries, model files, and ignored experiment artifacts out of Git.

Examples:

```text
feat(runtime): isolate Ollama in the project
fix(runtime): retain partial streams after interruption
docs(readme): explain project setup on macOS
docs(results): summarize six-condition results
```
