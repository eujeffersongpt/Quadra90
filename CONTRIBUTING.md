# Contributing to Quadra90

Thank you for helping improve Quadra90. Contributions in English or Brazilian Portuguese are welcome.

## Report a problem or propose a change

- Search existing issues first. Report one reproducible problem per issue.
- Include the branch and commit/version, operating system or device, steps to reproduce, expected and actual behavior, and relevant non-sensitive logs or captures.
- For gameplay proposals, describe the current limitation, the desired behavior and how it could be measured. Large architectural changes should be discussed before implementation.

## Development workflow

1. Fork the repository and create a focused branch from the relevant development branch.
2. Follow the setup in [README.md](README.md). Keep the original checkpoint intact; materialize the visual revisions in a fresh checkout where necessary.
3. Make small, reviewable changes. Preserve core gameplay and existing tests when working on visuals.
4. Run the tests relevant to your changes. For the standalone lab, use `python3 labs/quadra90_ufl_lab.py`; for Godot, follow the native/Android workflow instructions.
5. Open a pull request explaining the motivation, changes, evidence, and anything not tested. Do not report a successful native or device build unless it was actually run.
6. For assets, provide source, creator, license, modification and redistribution permissions, attribution, and affected files.

Do not submit extracted proprietary assets, credentials, signing keys, personal data, or third-party materials without redistribution permission. By submitting original contributions intended for the MIT-licensed project, you agree to make those contributions available under [MIT](LICENSE); separately licensed material must be identified and approved first.

## Review and communication

Keep discussions respectful, specific and focused on the work. Test results should distinguish local unit tests, CI, editor imports, emulation and physical device testing. A passing unit test is not on its own proof of Android readiness.

## Português

Abra uma issue com versão, passos reproduzíveis, resultado esperado/obtido e evidência sem dados pessoais. Para contribuir, trabalhe em branch separada, preserve as regressões e informe exatamente os testes executados. Novos assets precisam de comprovação de procedência, licença e permissões. Não inclua credenciais nem material proprietário extraído.
