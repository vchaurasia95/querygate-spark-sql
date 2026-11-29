# Releasing querygate-spark to PyPI

The package is built locally and uploaded by the maintainer. Nothing in this repository uploads automatically.

## One-time setup

1. Create accounts on **TestPyPI** (https://test.pypi.org/account/register/) and **PyPI**
   (https://pypi.org/account/register/). Verify the e-mail address on both.
2. Enable **two-factor authentication** on both accounts (Account settings → Two factor authentication).
   PyPI requires 2FA for uploads.
3. Create an **API token** on each site (Account settings → API tokens → Add API token). For the first upload
   the scope must be "Entire account", because the project does not exist yet. After the first release, replace
   it with a token scoped to the `querygate-spark` project.
4. Store the tokens in `~/.pypirc` (on Windows `%USERPROFILE%\.pypirc`). Never commit this file.

   ```ini
   [distutils]
   index-servers =
       pypi
       testpypi

   [pypi]
   username = __token__
   password = pypi-...your PyPI token...

   [testpypi]
   repository = https://test.pypi.org/legacy/
   username = __token__
   password = pypi-...your TestPyPI token...
   ```

## Each release

1. Update the version in `src/querygate_spark/__init__.py` (`__version__`) and in `CITATION.cff`.
2. Run the tests, then build and check:

   ```bash
   python -m pip install --upgrade build twine
   python -m pytest
   rm -rf dist/                     # PowerShell: Remove-Item -Recurse -Force dist
   python -m build                  # creates dist/*.whl and dist/*.tar.gz
   python -m twine check dist/*
   ```

3. Upload to **TestPyPI** and test the install in a clean virtual environment:

   ```bash
   python -m twine upload --repository testpypi dist/*
   python -m venv /tmp/qg-test && /tmp/qg-test/bin/pip install \
       --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ \
       "querygate-spark[llm]"
   /tmp/qg-test/bin/querygate check --mode rules some_query.sql
   ```

   (`--extra-index-url` lets the dependencies, sqlglot and litellm, install from the real PyPI.)

4. Upload to **PyPI**:

   ```bash
   python -m twine upload dist/*
   ```

5. Tag the release (`git tag -a vX.Y.Z -m "..."`), push the tag, and publish a GitHub release. Zenodo archives
   GitHub releases and issues a new version DOI under the same concept DOI.

## Alternative: trusted publishing from GitHub Actions

PyPI's trusted publishing avoids long-lived tokens: GitHub Actions authenticates to PyPI through OIDC.

1. On PyPI, open the project (or "Your projects → Publishing" for a project that doesn't exist yet) and add a
   trusted publisher with owner `vchaurasia95`, repository `querygate-spark-sql`, workflow `publish.yml`, and
   environment `pypi`.
2. In the GitHub repository, create an environment named `pypi` (Settings → Environments). Optionally require a
   reviewer.
3. `.github/workflows/publish.yml` (included, inactive until the steps above are done) builds the package and
   publishes it when a GitHub release is published.
