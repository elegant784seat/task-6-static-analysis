# Домашнее задание 6. Статический анализ и CI

Для локального запуска нужны Python 3.12 и Java 17 или новее в `PATH`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-analysis.txt
python scripts/static_analysis.py
```

Команда сохраняет журнал в `static-analysis.md`. На GitHub этот Markdown
появляется на странице **Actions → Static analysis and tests → Summary**.
При успешном прогоне файл доступен в артефакте `static-analysis-report`.

- [Аналитическая часть отчёта](REPORT.md)
- [Вывод анализаторов до исправлений и анализ тестов](analysis-evidence/)
- [Адрес публичного репозитория](GitHubURL.txt)
