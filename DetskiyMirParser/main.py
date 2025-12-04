import requests
import json
import time
from typing import Dict, List, Optional


class DetmirAPI:
    def __init__(self):
        self.base_url = "https://api.detmir.ru/v4/products"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
            'Referer': 'https://www.detmir.ru/',
            'Origin': 'https://www.detmir.ru',
        }

    def get_products(
            self,
            search_query: str = "кабель",
            limit: int = 36,
            offset: int = 0,
            region: str = "RU-MOW",
            sort_by: str = "popularity:desc"
    ) -> Optional[Dict]:
        """
        Получает товары по API

        Args:
            search_query: Поисковый запрос
            limit: Количество товаров за один запрос
            offset: Смещение для пагинации
            region: Регион (например, RU-MOW для Москвы)
            sort_by: Сортировка (popularity:desc, price:asc, price:desc и т.д.)

        Returns:
            Словарь с данными товаров или None в случае ошибки
        """
        params = {
            'filter': f'autoFilter:true;driver:detectum;platform:web;promo:false;site:detmir;useToggleFilter:true;withregion:{region}',
            'expand': 'meta.filter.info,meta.filters.delivery_speed,webp',
            'exclude': 'stores',
            'limit': limit,
            'offset': offset,
            'sort': sort_by,
            'search': search_query,
            'searchType': 'common',
            'platform': 'web',
            'showDisabledFilters': 'false'
        }

        try:
            response = requests.get(
                self.base_url,
                params=params,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при запросе к API: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"Ошибка при разборе JSON: {e}")
            return None

    def get_multiple_pages(
            self,
            search_query: str = "кабель",
            total_limit: int = 100,
            items_per_page: int = 36,
            region: str = "RU-MOW"
    ) -> List[Dict]:
        """
        Получает товары с нескольких страниц

        Args:
            search_query: Поисковый запрос
            total_limit: Общее количество товаров для получения
            items_per_page: Количество товаров на страницу
            region: Регион

        Returns:
            Список всех товаров
        """
        all_products = []
        max_pages = (total_limit + items_per_page - 1) // items_per_page

        for page in range(max_pages):
            offset = page * items_per_page
            current_limit = min(items_per_page, total_limit - len(all_products))

            if current_limit <= 0:
                break

            print(f"Получение страницы {page + 1}, смещение: {offset}")

            data = self.get_products(
                search_query=search_query,
                limit=current_limit,
                offset=offset,
                region=region
            )

            if data and isinstance(data, list):
                all_products.extend(data)
                print(f"Получено {len(data)} товаров")

                if len(data) < current_limit:
                    print("Получены все доступные товары")
                    break
            else:
                print("Не удалось получить данные")
                break

            # Задержка между запросами, чтобы не нагружать сервер
            time.sleep(1)

        return all_products


def save_to_json(data: List[Dict], filename: str = "detmir_products.json"):
    """
    Сохраняет данные в JSON файл

    Args:
        data: Данные для сохранения
        filename: Имя файла
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Данные успешно сохранены в файл: {filename}")
        print(f"Всего товаров: {len(data)}")
    except Exception as e:
        print(f"Ошибка при сохранении файла: {e}")


def extract_product_info(products: List[Dict]) -> List[Dict]:
    """
    Извлекает основную информацию о товарах

    Args:
        products: Список товаров

    Returns:
        Список с основной информацией о товарах
    """
    simplified_products = []

    for product in products:
        # Извлекаем только нужные поля
        simplified = {
            'id': product.get('id'),
            'title': product.get('title'),
            'price': product.get('price', {}).get('price') if product.get('price') else None,
            'currency': product.get('price', {}).get('currency') if product.get('price') else None,
            'old_price': product.get('old_price', {}).get('price') if product.get('old_price') else None,
            'discount_percentage': product.get('discount_percentage'),
            'brand': product.get('brands', [{}])[0].get('title') if product.get('brands') else None,
            'article': product.get('article'),
            'rating': product.get('rating'),
            'review_count': product.get('review_count'),
            'available_online': bool(product.get('available', {}).get('online', {}).get('warehouse_codes')),
            'link': product.get('link', {}).get('web_url') if product.get('link') else None,
            'promo': product.get('promo'),
            'is_sale': product.get('is_sale'),
            'bonus': product.get('bonus'),
            'categories': product.get('categories_for_data_layer', []),
            'main_category': product.get('categories_for_data_layer', [{}])[-1].get('name') if product.get(
                'categories_for_data_layer') else None
        }

        # Добавляем промо-метки
        labels = product.get('labels', [])
        simplified['promo_labels'] = [
            {
                'name': label.get('name'),
                'title': label.get('title'),
                'short_title': label.get('short_title')
            }
            for label in labels
        ]

        simplified_products.append(simplified)

    return simplified_products


def extract_minimal_info(products: List[Dict]) -> List[Dict]:
    """
    Извлекает минимальную информацию о товарах

    Args:
        products: Список товаров

    Returns:
        Список с минимальной информацией о товарах
    """
    minimal_products = []

    for product in products:
        # Извлекаем только самые основные поля
        minimal = {
            'title': product.get('title'),
            'current_price': product.get('price', {}).get('price') if product.get('price') else None,
            'currency': product.get('price', {}).get('currency') if product.get('price') else 'RUB',
            'description': product.get('description', '').replace('<p>', '').replace('</p>', '').strip(),
            'review_count': product.get('review_count'),
            'link': product.get('link', {}).get('web_url') if product.get('link') else None,
            'rating': product.get('rating'),
            'id': product.get('id'),
            'article': product.get('article')
        }

        # Если есть старая цена, добавляем информацию о скидке
        if product.get('old_price'):
            old_price = product.get('old_price', {}).get('price')
            if old_price:
                minimal['old_price'] = old_price
                # Рассчитываем скидку в процентах, если есть обе цены
                if minimal['current_price'] and old_price:
                    discount = ((old_price - minimal['current_price']) / old_price) * 100
                    minimal['discount_percentage'] = round(discount, 1)

        # Добавляем информацию о бренде, если есть
        if product.get('brands'):
            minimal['brand'] = product.get('brands', [{}])[0].get('title')

        minimal_products.append(minimal)

    return minimal_products


def main():
    """Основная функция"""
    api = DetmirAPI()

    # Получаем товары
    print("Начинаем получение товаров...")
    products = api.get_multiple_pages(
        search_query="кабель",
        total_limit=100,
        items_per_page=36,
        region="RU-MOW"
    )

    if not products:
        print("Не удалось получить товары")
        return

    # Сохраняем полные данные
    save_to_json(products, "detmir_full_data.json")

    # Создаем упрощенную версию
    simplified = extract_product_info(products)
    save_to_json(simplified, "detmir_simplified.json")

    # Создаем минимальную версию
    minimal = extract_minimal_info(products)
    save_to_json(minimal, "detmir_minimal.json")

    # Выводим статистику
    print("\n" + "=" * 50)
    print("СТАТИСТИКА:")
    print("=" * 50)

    # Количество товаров по брендам
    brands = {}
    for product in minimal:
        brand = product.get('brand', 'Не указан')
        brands[brand] = brands.get(brand, 0) + 1

    print(f"Всего товаров: {len(products)}")

    # Количество товаров с отзывами
    products_with_reviews = sum(1 for p in minimal if p.get('review_count', 0) > 0)
    print(f"Товаров с отзывами: {products_with_reviews}")

    # Средний рейтинг (только для товаров с рейтингом)
    ratings = [p.get('rating') for p in minimal if p.get('rating', 0) > 0]
    if ratings:
        avg_rating = sum(ratings) / len(ratings)
        print(f"Средний рейтинг: {avg_rating:.2f} из 5")

    # Средняя цена
    prices = [p.get('current_price') for p in minimal if p.get('current_price')]
    if prices:
        avg_price = sum(prices) / len(prices)
        print(f"Средняя цена: {avg_price:.2f} ₽")
        print(f"Минимальная цена: {min(prices)} ₽")
        print(f"Максимальная цена: {max(prices)} ₽")

    # Топ брендов
    print("\nТоп брендов:")
    for brand, count in sorted(brands.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  {brand}: {count} товаров")

    # Примеры товаров из минимального набора
    print("\nПримеры товаров (первые 3 из минимального набора):")
    for i, product in enumerate(minimal[:3], 1):
        print(f"\n{i}. {product.get('title')}")
        print(f"   Цена: {product.get('current_price')} ₽")
        if product.get('old_price'):
            print(f"   Старая цена: {product.get('old_price')} ₽ (скидка {product.get('discount_percentage')}%)")
        print(f"   Рейтинг: {product.get('rating') or 'Нет оценок'} ({product.get('review_count') or 0} отзывов)")
        print(f"   Бренд: {product.get('brand', 'Не указан')}")

        # Обрезаем описание для вывода
        description = product.get('description', '')[:100] + "..." if len(
            product.get('description', '')) > 100 else product.get('description', '')
        if description:
            print(f"   Описание: {description}")




if __name__ == "__main__":
    main()

    print("\n" + "=" * 50)
    print("ФАЙЛЫ СОЗДАНЫ:")
    print("=" * 50)
    print("1. detmir_full_data.json - полные данные о товарах")
    print("2. detmir_simplified.json - упрощенные данные (основная информация)")
    print("3. detmir_minimal.json - минимальные данные (название, цена, описание, отзывы, ссылка, рейтинг)")