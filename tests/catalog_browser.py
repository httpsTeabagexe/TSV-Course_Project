from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


def check_catalog():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.goto("http://localhost:8002")
        title = "Каталог [Тест] " + uuid4().hex
        card = page.locator("#card")
        filters = page.locator("#filters")
        card.get_by_label("Название", exact=True).fill(title)
        card.get_by_label("Описание").fill("Проверка карточки")
        card.get_by_label("Технологии", exact=False).fill("Python")
        card.get_by_text("Добавить ссылку").click()
        card.get_by_label("Имя ссылки").fill("Репозиторий")
        card.get_by_label("Адрес ссылки").fill("https://example.org/course")
        card.get_by_text("Сохранить").click()
        article = page.locator("article").filter(has_text=title)
        expect(article.get_by_role("link", name="Репозиторий")).to_be_visible()
        article.get_by_text("Изменить").click()
        expect(card.get_by_label("Название", exact=True)).to_have_value(title)
        card.get_by_label("Статус").select_option("В работе")
        card.get_by_label("Технологии", exact=False).fill("FastAPI\nMongoDB")
        card.get_by_label("Имя ссылки").fill("Документация")
        card.get_by_label("Адрес ссылки").fill("https://example.org/docs")
        card.get_by_text("Сохранить").click()
        expect(article).to_contain_text("MongoDB")
        filters.get_by_label("Часть названия").fill("[тЕсТ]")
        filters.get_by_label("Технология").fill("mongodb")
        filters.get_by_label("Статус").select_option("В работе")
        filters.get_by_text("Найти").click()
        expect(article.get_by_role("link", name="Документация")).to_have_attribute("href", "https://example.org/docs")
        filters.get_by_label("Статус").select_option("Завершён")
        filters.get_by_text("Найти").click()
        expect(page.locator("#list")).to_have_text("Проектов нет")
        page.get_by_text("Обновить отчёт").click()
        expect(page.locator("#counts")).to_have_text("Запланирован: 0 · В работе: 1 · Завершён: 0")
        browser.close()


if __name__ == "__main__":
    check_catalog()
