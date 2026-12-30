# Use of GitHub

- **`main`:** only finished and tested work.
- **`develop`:** where the work of the current stage comes together.
- **Work branches:** they start from `develop` and are named `type/description`, such as `feat/task-crud`.
- **Path:** work branch, pull request to `develop` with CI passing and, at the end, pull request from `develop` to `main` with a version tag.
- **Commits:** [Conventional Commits](https://www.conventionalcommits.org), in English, imperative and up to 72 characters. Types: `feat`, `fix`, `test`, `docs`, `refactor`, `ci`, `build` and `chore`.
- **Pull requests:** they say what changes, why and how to test it.
- **CI:** lint, format, missing migrations, tests with PostgreSQL and build of the images.
- **Never uploaded:** `.env`, keys or real data.
