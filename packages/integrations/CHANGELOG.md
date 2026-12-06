# Changelog

All notable changes to `equicast-integrations` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Trading 212 History export: buys and sells are read, other rows are skipped and counted, and splits and other corporate actions are flagged.
- Generic CSV readers for a list of positions and for a list of dated trades, now in their own package.
