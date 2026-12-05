# Release Process for Netto

This document describes how to release a new version of Netto to PyPI.

## Prerequisites

### 1. Set up PyPI Trusted Publishing

The project uses PyPI's trusted publishing (OpenID Connect) which is more secure than API tokens. You need to configure this once:

#### For TestPyPI (recommended to test first):

1. Go to https://test.pypi.org and log in (create account if needed)
2. Go to Account Settings → Publishing → Add a new pending publisher
3. Fill in the form:
   - **PyPI Project Name**: `netto`
   - **Owner**: `0-k` (your GitHub username/org)
   - **Repository name**: `netto`
   - **Workflow name**: `publish_test.yml`
   - **Environment name**: `testpypi`
4. Click "Add"

#### For PyPI (production):

`netto` already exists on PyPI, so the publisher is added to the project
itself (a "pending publisher" is only for projects that don't exist yet):

1. Go to https://pypi.org/manage/project/netto/settings/publishing/ and log in
2. Under "Add a new publisher", choose **GitHub** and fill in:
   - **Owner**: `0-k`
   - **Repository name**: `netto`
   - **Workflow name**: `publish.yml`
   - **Environment name**: `pypi`
3. Click "Add"

### 2. Create GitHub Environments

Create the required environments in your GitHub repository:

1. Go to your repository on GitHub
2. Navigate to Settings → Environments
3. Create two environments:
   - **testpypi** (for test releases)
   - **pypi** (for production releases)
4. (Optional) Add protection rules to require approval before publishing

## Release Process

### Step 1: Update Version

Update the version number in `pyproject.toml`:

```bash
# In pyproject.toml
version = "X.Y.Z"
```

### Step 2: Update CHANGELOG

Add release notes to `CHANGELOG.md` following the existing format (create if it doesn't exist):

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- New features

### Changed
- Changes to existing functionality

### Fixed
- Bug fixes

### Deprecated
- Soon-to-be removed features

### Removed
- Removed features

### Security
- Security fixes
```

### Step 3: Test the Build Locally

```bash
# Install build tools
pip install build twine

# Build the package
python -m build

# Check the built package
twine check dist/*

# Optionally, test install locally
pip install dist/netto-X.Y.Z-py3-none-any.whl
```

### Step 4: Commit and Push

```bash
git add pyproject.toml CHANGELOG.md
git commit -m "chore: bump version to X.Y.Z"
git push origin master
```

### Step 5: Test on TestPyPI (Recommended)

1. Go to GitHub Actions
2. Select "Publish to TestPyPI" workflow
3. Click "Run workflow" → "Run workflow"
4. Wait for the workflow to complete
5. Test installing from TestPyPI:
   ```bash
   pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple netto
   ```

### Step 6: Push a Version Tag

```bash
git checkout master && git pull
git tag vX.Y.Z
git push origin vX.Y.Z
```

The tag must match `version` in `pyproject.toml` (without the `v`), and
`CHANGELOG.md` must have a `## [X.Y.Z]` section; otherwise the workflow stops
before anything is published.

### Step 7: Automatic Publishing

The tag push starts the "Publish to PyPI" workflow (`publish.yml`), which:
1. Checks the tag against the package version and the CHANGELOG
2. Runs ruff and the test suite
3. Builds the sdist and wheel and runs `twine check --strict`
4. Publishes to PyPI via trusted publishing (the `pypi` environment)
5. Creates the GitHub release `vX.Y.Z` with the CHANGELOG section as notes
   and the built files attached

Don't create the GitHub release by hand: the workflow does it after PyPI has
accepted the upload. You can monitor the progress in the "Actions" tab.

If a step fails after the tag was pushed (e.g. the trusted publisher was not
configured yet), fix the cause and either re-run the failed jobs, or open
Actions → "Publish to PyPI" → "Run workflow" and pick the **tag** (not a
branch) under "Use workflow from".

### Step 8: Verify the Release

1. Check that the package appears on PyPI: https://pypi.org/project/netto/
2. Test installing the package:
   ```bash
   pip install netto
   ```
3. Verify the version:
   ```bash
   python -c "import netto; print(netto.__version__)"
   ```

## Troubleshooting

### Trusted Publishing Not Set Up

**Error**: `Error: Invalid or non-existent authentication information`

**Solution**: Make sure you've configured trusted publishing on PyPI/TestPyPI (see Prerequisites above).

### Environment Not Found

**Error**: `Environment not found`

**Solution**: Create the required environments in GitHub repository settings.

### Build Fails

**Error**: Build process fails during GitHub Action

**Solution**:
1. Check the GitHub Actions logs
2. Try building locally with `python -m build`
3. Ensure all files are committed and pushed

### Tag Does Not Match the Version

**Error**: `Tag vX.Y.Z does not match version ... in pyproject.toml`

**Solution**: Delete the tag (`git tag -d vX.Y.Z && git push origin :refs/tags/vX.Y.Z`),
fix the version on master, and tag again. Nothing was published.

### Package Already Exists

**Error**: `File already exists`

**Solution**: You cannot re-upload the same version. Increment the version number and try again.

## Version Numbering

Netto follows [Semantic Versioning](https://semver.org/):

- **MAJOR** version (X.0.0): Incompatible API changes
- **MINOR** version (0.X.0): New functionality, backwards compatible
- **PATCH** version (0.0.X): Bug fixes, backwards compatible

Examples:
- `0.1.0` → `0.1.1`: Bug fix release
- `0.1.0` → `0.2.0`: New features, backwards compatible
- `0.9.0` → `1.0.0`: First stable release with API guarantees
- `1.0.0` → `2.0.0`: Breaking changes to API

## Pre-releases

For alpha/beta releases, append to the version:

```
version = "0.2.0a1"  # Alpha release
version = "0.2.0b1"  # Beta release
version = "0.2.0rc1" # Release candidate
```

## Quick Reference

```bash
# Complete release checklist
1. Update version in pyproject.toml
2. Update CHANGELOG.md
3. python -m build && twine check dist/*
4. git commit -am "chore: bump version to X.Y.Z" && git push
5. Optional: test on TestPyPI (via GitHub Actions)
6. git tag vX.Y.Z && git push origin vX.Y.Z
7. Automatic: tests, PyPI publish, GitHub release
8. Verify on PyPI
```
