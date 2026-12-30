# Changelog

All notable changes to `coasys` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Calendar Versioning](https://calver.org/).

## [Unreleased]

### Fixed

- Validation now includes automatic validation playbooks and configured validation commands. It honors per-playbook environment, directory and timeout settings while keeping manual playbooks separate from detected commands.
- Isolated the API and CLI test workspaces when a temporary directory sits inside another project.
- Clarified the local verification steps when hosted workflows are unavailable.

## [2026.12.29] (planned)

### Changed

- Use calendar versions in the form `YYYY.MM.DD`, with an optional same-day revision. Earlier release identifiers remain unchanged.

## [0.1.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.
