# GitMen

GitMen is a command-line tool designed to streamline dependency management and Git repository status checks across multiple projects.

For more information, you can visit the [GitMen project page on PyPI](https://pypi.org/project/gitmen)

## Installation

### Prerequisites

- Python 3.x installed
- npm installed (for Node.js projects)
- Git installed

### Installation Steps

1. **Install GitMen via pip** (recommended):

   ```bash
   pip install gitmen
   ```

2. **Clone the GitMen repository** (optional, if you want to modify the source code):

   ```bash
   git clone https://github.com/lucasferreiralimax/gitmen.git
   cd gitmen
   ```

3. **Install it in editable mode** (if you cloned the repository):

   ```bash
   pip install -e .
   ```

   The `gitmen` command is now available in your shell.

### Running the tests

```bash
pip install -e . pytest
pytest
```

## Usage

Running `gitmen` with no arguments opens an interactive menu. Project names are
relative to the base directory (`~/Documents` by default, change it with `-b`).

### Basic Commands

- **Update the dependencies of one or more projects to their latest version, then commit and push:**

  ```bash
  gitmen -u my-project
  gitmen -u project-a,project-b
  ```

- **Ignore specific dependencies during updates:**

  ```bash
  gitmen -u my-project -i dependency1,dependency2
  ```

- **Use a custom commit message, or commit without pushing:**

  ```bash
  gitmen -u my-project -m "chore: update deps"
  gitmen -u my-project --no-push
  ```

- **Check outdated dependencies across all projects (interactive):**

  ```bash
  gitmen -a
  ```

- **Check Git status in all projects:**

  ```bash
  gitmen -g
  ```

- **Update dependencies using `npm-check-updates` and commit changes:**

  ```bash
  gitmen -n my-project -m "your custom commit message"
  ```

- **Use another base directory (the order of the options does not matter):**

  ```bash
  gitmen -b ~/code -g
  ```

### Additional Commands

- **Run a command in every project that has a `package.json`:**

  ```bash
  gitmen -s npm run build
  gitmen -s "npm run lint -- --fix"
  ```

- **Run an Angular-specific update process (`ng update`, then commit):**

  ```bash
  gitmen ng my-angular-app
  ```

- **Fix Expo project dependencies (`npx expo install --fix`, no commit):**

  ```bash
  gitmen expo my-expo-app
  ```

### Repository and GitHub Integration

- **Compare who you follow with who follows you back:**

  ```bash
  gitmen github
  ```

- **Clone repositories from GitHub by username** (existing folders are skipped):

  ```bash
  gitmen clone username
  gitmen clone username repo-a,repo-b
  ```

GitMen reads a token from `GITHUB_TOKEN` (or `GH_TOKEN`) when set. Otherwise it
uses the token saved by `gitmen github` in `~/.gitmen_github.json` (readable only
by your user). With a token of your own account, `clone` also lists your private
repositories, and the GitHub rate limit goes from 60 to 5000 requests per hour.

### Language and Version

- **Select the language for the CLI interface:**

  ```bash
  gitmen language
  ```

- **Display program version:**

  ```bash
  gitmen -v
  ```

- **Display help message:**

  ```bash
  gitmen --help
  ```

## Learn More

### :performing_arts: Com quem você pode conversar sobre o projeto?

#### Who can you talk to about the project?

#### ¿Con quién puedes hablar sobre el proyecto?

#### С кем вы можете поговорить о проекте?

#### 誰がプロジェクトについて話すことができますか？

#### À qui pouvez-vous parler du projet?

#### Proje ile ilgili kiminle konuşabilirsin ?

#### 你能谈谈这个项目吗？

- :ghost: [@lucasferreiralimax](https://github.com/lucasferreiralimax)
- :email: [lucasferreiralimax@gmail.com](mailto:lucasferreiralimax@gmail.com)
  `
