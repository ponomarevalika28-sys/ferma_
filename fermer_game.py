import arcade
import random
import time
import json
import os
import math

# Константы
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
SCREEN_TITLE = "Фермерская ферма"

# Размеры клеток
CELL_SIZE = 64
GRID_WIDTH = 10
GRID_HEIGHT = 8
GRID_OFFSET_X = 200
GRID_OFFSET_Y = 150  # Сдвинул ниже, чтобы освободить место для ларька сверху

# Цвета
COLOR_BACKGROUND = (45, 45, 45)
COLOR_SOIL = (80, 45, 30)
COLOR_SOIL_WET = (70, 55, 40)
COLOR_SOIL_OLD = (60, 35, 20)
COLOR_PLAYER = (200, 180, 100)
COLOR_NPC = (150, 100, 50)
COLOR_UI = (30, 30, 30, 200)

# Файл сохранения
SAVE_FILE = "farm_save.json"


# Класс для грядки
class SoilTile:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.is_tilled = False
        self.is_watered = False
        self.crop = None
        self.time_tilled = 0

    def to_dict(self):
        data = {
            "is_tilled": self.is_tilled,
            "is_watered": self.is_watered,
            "time_tilled": self.time_tilled
        }
        if self.crop:
            data["crop"] = {
                "crop_type": self.crop.crop_type,
                "rarity_multiplier": self.crop.rarity_multiplier,
                "rarity_name": self.crop.rarity_name,
                "growth_time": self.crop.growth_time,
                "time_planted": self.crop.time_planted,
                "is_mature": self.crop.is_mature,
                "harvests_left": self.crop.harvests_left,
                "regrow_time": self.crop.regrow_time
            }
        return data

    def from_dict(self, data):
        self.is_tilled = data["is_tilled"]
        self.is_watered = data["is_watered"]
        self.time_tilled = data["time_tilled"]
        if "crop" in data:
            crop_data = data["crop"]
            self.crop = Crop(
                crop_data["crop_type"],
                crop_data["rarity_multiplier"],
                crop_data["rarity_name"],
                crop_data["growth_time"]
            )
            self.crop.time_planted = crop_data["time_planted"]
            self.crop.is_mature = crop_data["is_mature"]
            self.crop.harvests_left = crop_data["harvests_left"]
            self.crop.regrow_time = crop_data["regrow_time"]

    def update(self, current_time):
        if self.is_tilled and not self.crop:
            if current_time - self.time_tilled > 180:
                self.is_tilled = False
                self.is_watered = False


# Класс для растения
class Crop:
    def __init__(self, crop_type, rarity_multiplier, rarity_name, growth_time):
        self.crop_type = crop_type
        self.rarity_multiplier = rarity_multiplier
        self.rarity_name = rarity_name
        self.growth_time = growth_time
        self.time_planted = time.time()
        self.is_mature = False
        self.harvests_left = 3 if crop_type == "tomato" else 1
        self.regrow_time = 0

    def get_growth_progress(self):
        if self.is_mature:
            return 1.0
        elapsed = time.time() - self.time_planted
        return min(elapsed / self.growth_time, 1.0)

    def update(self):
        if not self.is_mature:
            if time.time() - self.time_planted >= self.growth_time:
                self.is_mature = True
                self.regrow_time = time.time()
        elif self.crop_type == "tomato" and self.harvests_left > 0:
            if time.time() - self.regrow_time >= self.growth_time:
                self.is_mature = True

    def harvest(self):
        if self.crop_type == "tomato":
            self.harvests_left -= 1
            if self.harvests_left > 0:
                self.is_mature = False
                self.regrow_time = time.time()
        return self.crop_type, self.rarity_multiplier


# Класс для меню выбора семян
class SeedMenu:
    def __init__(self, center_x, center_y):
        self.center_x = center_x
        self.center_y = center_y
        self.width = 300
        self.height = 200
        self.options = [
            {"name": "tomato", "icon": "🍅", "color": (255, 100, 100), "price": 1, "count": 0},
            {"name": "cabbage", "icon": "🥬", "color": (100, 255, 100), "price": 2, "count": 0},
            {"name": "carrot", "icon": "🥕", "color": (255, 150, 50), "price": 3, "count": 0},
            {"name": "beet", "icon": "🫒", "color": (150, 50, 150), "price": 5, "count": 0}
        ]
        self.selected_index = 0
        self.active = True

    def update_seed_counts(self, seeds):
        """Обновление количества семян"""
        for option in self.options:
            option["count"] = seeds[option["name"]]

    def draw(self):
        if not self.active:
            return

        left = self.center_x - self.width // 2
        right = self.center_x + self.width // 2
        bottom = self.center_y - self.height // 2
        top = self.center_y + self.height // 2

        # Рисуем фон меню
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (0, 0, 0, 200))
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, arcade.color.WHITE, 2)

        # Заголовок
        arcade.draw_text("ВЫБЕРИТЕ СЕМЕНА", self.center_x - 90, self.center_y + 70,
                         arcade.color.YELLOW, 14)

        # Рисуем опции в сетке 2x2
        for i, option in enumerate(self.options):
            col = i % 2
            row = i // 2

            x = self.center_x - 70 + col * 140
            y = self.center_y + 20 - row * 70

            # Подсветка выбранного
            if i == self.selected_index:
                arcade.draw_lrbt_rectangle_outline(x - 50, x + 50, y - 25, y + 25, arcade.color.YELLOW, 2)

            # Иконка
            arcade.draw_text(option["icon"], x - 15, y - 5, option["color"], 30)

            # Название
            arcade.draw_text(option["name"], x - 25, y - 25, arcade.color.WHITE, 10)

            # Количество
            if option["count"] > 0:
                arcade.draw_text(f"x{option['count']}", x + 20, y + 5, arcade.color.GREEN, 12)
            else:
                arcade.draw_text("НЕТ", x + 20, y + 5, arcade.color.RED, 12)

        # Инструкция
        arcade.draw_text("↑↓ - выбрать    ENTER - посадить    ESC - отмена",
                         self.center_x - 130, self.center_y - 70,
                         arcade.color.GRAY, 12)

    def move_selection(self, direction):
        """Перемещение выбора (direction: 1 вниз, -1 вверх)"""
        self.selected_index = (self.selected_index + direction) % len(self.options)

    def get_selected_seed(self):
        """Получить выбранное семя"""
        if self.options[self.selected_index]["count"] > 0:
            return self.options[self.selected_index]["name"]
        return None


# Класс для начального окна
class StartScreen:
    def __init__(self):
        self.start_time = time.time()
        self.duration = 20  # Уменьшил до 20 секунд

    def draw(self):
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 200))

        arcade.draw_text("ДОБРО ПОЖАЛОВАТЬ В ФЕРМУ!",
                         SCREEN_WIDTH // 2 - 250, SCREEN_HEIGHT // 2 + 150,
                         arcade.color.GOLD, 24, width=500, align="center")

        controls = [
            "УПРАВЛЕНИЕ:",
            "WASD - перемещение",
            "E - взаимодействие (сбор урожая / открыть меню семян)",
            "F - закончить день (автосохранение)",
            "F11 - полноэкранный режим",
            "",
            "ИНСТРУМЕНТЫ:",
            "1 - лопата (вскопать грядку)",
            "2 - лейка (полить грядку)",
            "3 - открыть меню выбора семян",
            "",
            "ПОСАДКА РАСТЕНИЙ:",
            "1. Вскопайте грядку (1 + ЛКМ по земле)",
            "2. Выберите семена (3) и нажмите ENTER",
            "3. Подойдите к грядке и нажмите E для посадки",
            "4. Полейте грядку (2 + ЛКМ)",
            "",
            "КУЛЬТУРЫ:",
            "🍅 Помидор: 1💰 (рост 30с, 3 урожая)",
            "🥬 Капуста: 2💰 (рост 10с, 1 урожай)",
            "🥕 Морковь: 3💰 (рост 60с, 1 урожай)",
            "🫒 Свекла: 5💰 (рост 120с, 1 урожай)",
            "",
            "РЕДКОСТИ:",
            "Обычная (70%) - цена x1",
            "Серебряная (20%) - цена x1.05",
            "Золотая (5%) - цена x1.2",
            "Радужная (3%) - цена x2",
            "Черная (2%) - цена x3"
        ]

        y_offset = SCREEN_HEIGHT // 2 + 100
        for line in controls:
            arcade.draw_text(line, SCREEN_WIDTH // 2 - 200, y_offset, arcade.color.WHITE, 12)
            y_offset -= 20

        remaining = max(0, self.duration - (time.time() - self.start_time))
        arcade.draw_text(f"Игра начнется через: {int(remaining)}с",
                         SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 - 150,
                         arcade.color.YELLOW, 16)

    def is_finished(self):
        return time.time() - self.start_time >= self.duration


# Класс игры
class FermerGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE, resizable=True)
        arcade.set_background_color(COLOR_BACKGROUND)

        # Игрок
        self.player_x = SCREEN_WIDTH // 2
        self.player_y = SCREEN_HEIGHT // 2
        self.player_speed = 5

        # Ресурсы
        self.energy = 100
        self.money = 100
        self.day = 1
        self.selected_tool = "hoe"  # hoe, water

        # Семена
        self.seeds = {"tomato": 5, "cabbage": 5, "carrot": 3, "beet": 2}
        self.selected_seed = "tomato"  # Выбранное для посадки семя

        # Статистика
        self.stats = {
            "tomato": 0, "cabbage": 0, "carrot": 0, "beet": 0,
            "silver": 0, "gold": 0, "rainbow": 0, "black": 0
        }

        # Данные растений
        self.crop_data = {
            "tomato": {"buy": 1, "sell": 2, "growth": 30, "icon": "🍅"},
            "cabbage": {"buy": 2, "sell": 3, "growth": 10, "icon": "🥬"},
            "carrot": {"buy": 3, "sell": 5, "growth": 60, "icon": "🥕"},
            "beet": {"buy": 5, "sell": 10, "growth": 120, "icon": "🫒"}
        }

        # Редкости
        self.rarities = [
            {"name": "normal", "chance": 70, "mult": 1.0, "color": (255, 255, 255)},
            {"name": "silver", "chance": 20, "mult": 1.05, "color": (200, 200, 255)},
            {"name": "gold", "chance": 5, "mult": 1.2, "color": (255, 215, 0)},
            {"name": "rainbow", "chance": 3, "mult": 2.0, "color": (255, 100, 255)},
            {"name": "black", "chance": 2, "mult": 3.0, "color": (80, 80, 80)}
        ]

        # Сетка грядок
        self.soil_tiles = [[SoilTile(x, y) for y in range(GRID_HEIGHT)] for x in range(GRID_WIDTH)]

        # NPC позиция - ПОСЕРЕДИНЕ СВЕРХУ
        self.npc_x = SCREEN_WIDTH // 2
        self.npc_y = SCREEN_HEIGHT - 50
        self.npc_radius = 100

        # Состояния
        self.shop_open = False
        self.seed_menu = None  # Меню выбора семян
        self.message = ""
        self.message_time = 0
        self.start_screen = StartScreen()

        # Управление
        self.keys_pressed = set()

        # Загружаем сохранение
        self.load_game()

    def save_game(self):
        save_data = {
            "money": self.money,
            "day": self.day,
            "seeds": self.seeds,
            "stats": self.stats,
            "player_x": self.player_x,
            "player_y": self.player_y,
            "soil_tiles": [[tile.to_dict() for tile in row] for row in self.soil_tiles]
        }

        try:
            with open(SAVE_FILE, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, indent=2)
            self.show_message("Игра сохранена!")
        except Exception as e:
            self.show_message(f"Ошибка сохранения: {e}")

    def load_game(self):
        if not os.path.exists(SAVE_FILE):
            return

        try:
            with open(SAVE_FILE, 'r', encoding='utf-8') as f:
                save_data = json.load(f)

            self.money = save_data["money"]
            self.day = save_data["day"]
            self.seeds = save_data["seeds"]
            self.stats = save_data["stats"]
            self.player_x = save_data["player_x"]
            self.player_y = save_data["player_y"]

            for x in range(GRID_WIDTH):
                for y in range(GRID_HEIGHT):
                    self.soil_tiles[x][y].from_dict(save_data["soil_tiles"][x][y])

            self.show_message("Игра загружена!")
        except Exception as e:
            self.show_message(f"Ошибка загрузки: {e}")

    def get_rarity(self):
        roll = random.randint(1, 100)
        cumulative = 0
        for rarity in self.rarities:
            cumulative += rarity["chance"]
            if roll <= cumulative:
                return rarity
        return self.rarities[0]

    def show_message(self, text):
        self.message = text
        self.message_time = time.time()

    def on_draw(self):
        self.clear()

        if not self.start_screen.is_finished():
            self.start_screen.draw()
            return

        # Рисуем NPC ПОСЕРЕДИНЕ СВЕРХУ
        arcade.draw_lrbt_rectangle_filled(
            self.npc_x - 50,
            self.npc_x + 50,
            self.npc_y - 30,
            self.npc_y + 30,
            COLOR_NPC
        )
        arcade.draw_text("🏪 МАГАЗИН", self.npc_x - 60, self.npc_y - 10, arcade.color.WHITE, 20)

        # Отрисовка сетки грядок
        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                tile = self.soil_tiles[x][y]
                screen_x = GRID_OFFSET_X + x * CELL_SIZE
                screen_y = GRID_OFFSET_Y + y * CELL_SIZE

                if tile.is_tilled:
                    current_time = time.time()
                    time_passed = current_time - tile.time_tilled

                    if tile.crop:
                        color = COLOR_SOIL_WET if tile.is_watered else COLOR_SOIL
                    else:
                        if time_passed > 150:
                            color = COLOR_SOIL_OLD
                        else:
                            darken = int(30 * (time_passed / 150))
                            color = (
                                max(COLOR_SOIL[0] - darken, 40),
                                max(COLOR_SOIL[1] - darken, 20),
                                max(COLOR_SOIL[2] - darken, 10)
                            )

                    arcade.draw_lrbt_rectangle_filled(
                        screen_x, screen_x + CELL_SIZE,
                        screen_y, screen_y + CELL_SIZE,
                        color
                    )

                    if not tile.crop and time_passed > 120:
                        remaining = max(0, 180 - time_passed)
                        arcade.draw_text(f"{int(remaining)}с",
                                         screen_x + 20, screen_y + 30,
                                         arcade.color.YELLOW, 10)

                if tile.crop:
                    progress = tile.crop.get_growth_progress()
                    center_x = screen_x + CELL_SIZE // 2
                    center_y = screen_y + CELL_SIZE // 2

                    if tile.crop.crop_type == "tomato":
                        base_color = (255, 100, 100)
                    elif tile.crop.crop_type == "cabbage":
                        base_color = (100, 255, 100)
                    elif tile.crop.crop_type == "carrot":
                        base_color = (255, 150, 50)
                    else:
                        base_color = (150, 50, 150)

                    rarity_color = (255, 255, 255)
                    for r in self.rarities:
                        if r["name"] == tile.crop.rarity_name:
                            rarity_color = r["color"]
                            break

                    color = (
                        int(base_color[0] * 0.7 + rarity_color[0] * 0.3),
                        int(base_color[1] * 0.7 + rarity_color[1] * 0.3),
                        int(base_color[2] * 0.7 + rarity_color[2] * 0.3)
                    )

                    arcade.draw_circle_filled(center_x, center_y, 20, color)

                    dist = ((self.player_x - center_x) ** 2 + (self.player_y - center_y) ** 2) ** 0.5
                    if dist < 60:
                        arcade.draw_lrbt_rectangle_filled(
                            center_x - 50, center_x + 50,
                            center_y + 20, center_y + 70,
                            (0, 0, 0, 200)
                        )

                        info = f"{self.crop_data[tile.crop.crop_type]['icon']} {tile.crop.rarity_name}"
                        arcade.draw_text(info, center_x - 40, center_y + 50, arcade.color.WHITE, 10)

                        if not tile.crop.is_mature:
                            remaining = max(0, int(tile.crop.growth_time - (time.time() - tile.crop.time_planted)))
                            arcade.draw_text(f"Осталось: {remaining}с", center_x - 40, center_y + 30,
                                             arcade.color.YELLOW, 10)
                        else:
                            arcade.draw_text("ГОТОВО!", center_x - 30, center_y + 30, arcade.color.GREEN, 10)

        # Отрисовка игрока
        arcade.draw_circle_filled(self.player_x, self.player_y, 20, COLOR_PLAYER)
        arcade.draw_circle_filled(self.player_x, self.player_y + 10, 15, (160, 140, 70))
        arcade.draw_circle_filled(self.player_x, self.player_y + 18, 6, (255, 255, 200))

        # Интерфейс СЛЕВА
        arcade.draw_lrbt_rectangle_filled(5, 200, 100, SCREEN_HEIGHT - 100, COLOR_UI)

        y_pos = SCREEN_HEIGHT - 120
        arcade.draw_text(f"⚡ {self.energy}/100", 10, y_pos, arcade.color.WHITE, 14)
        arcade.draw_text(f"💰 {self.money}", 10, y_pos - 25, arcade.color.YELLOW, 14)
        arcade.draw_text(f"📅 День {self.day}", 10, y_pos - 50, arcade.color.WHITE, 14)

        # Инструменты
        tools_y = y_pos - 85
        hoe_color = arcade.color.YELLOW if self.selected_tool == "hoe" else arcade.color.GRAY
        water_color = arcade.color.YELLOW if self.selected_tool == "water" else arcade.color.GRAY

        arcade.draw_text("1: Лопата", 10, tools_y, hoe_color, 14)
        arcade.draw_text("2: Лейка", 10, tools_y - 25, water_color, 14)

        # Выбранное семя
        arcade.draw_text("3: Семена:", 10, tools_y - 60, arcade.color.WHITE, 14)
        seed_icon = self.crop_data[self.selected_seed]["icon"]
        seed_color = (255, 255, 255)
        for r in self.rarities:
            if r["name"] == "normal":
                seed_color = r["color"]
        arcade.draw_text(f"{seed_icon} {self.selected_seed}", 10, tools_y - 85, seed_color, 12)
        arcade.draw_text(f"в наличии: {self.seeds[self.selected_seed]}", 10, tools_y - 105,
                         arcade.color.GREEN if self.seeds[self.selected_seed] > 0 else arcade.color.RED, 12)

        # Статистика
        stats_y = tools_y - 140
        arcade.draw_text("СТАТИСТИКА:", 10, stats_y, arcade.color.YELLOW, 12)
        arcade.draw_text(f"🍅:{self.stats['tomato']}", 10, stats_y - 20, arcade.color.WHITE, 11)
        arcade.draw_text(f"🥬:{self.stats['cabbage']}", 70, stats_y - 20, arcade.color.WHITE, 11)
        arcade.draw_text(f"🥕:{self.stats['carrot']}", 10, stats_y - 35, arcade.color.WHITE, 11)
        arcade.draw_text(f"🫒:{self.stats['beet']}", 70, stats_y - 35, arcade.color.WHITE, 11)
        arcade.draw_text(f"⭐:{self.stats['silver']}", 10, stats_y - 50, arcade.color.WHITE, 11)
        arcade.draw_text(f"💫:{self.stats['gold']}", 70, stats_y - 50, arcade.color.WHITE, 11)

        # Рисуем меню выбора семян если активно
        if self.seed_menu:
            self.seed_menu.draw()

        # Магазин
        if self.shop_open:
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 - 200,
                SCREEN_WIDTH // 2 + 200,
                SCREEN_HEIGHT // 2 - 160,
                SCREEN_HEIGHT // 2 + 160,
                (50, 50, 50)
            )
            arcade.draw_lrbt_rectangle_outline(
                SCREEN_WIDTH // 2 - 200,
                SCREEN_WIDTH // 2 + 200,
                SCREEN_HEIGHT // 2 - 160,
                SCREEN_HEIGHT // 2 + 160,
                arcade.color.WHITE, 2
            )
            arcade.draw_text("МАГАЗИН", SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT // 2 + 120, arcade.color.WHITE, 24)

            arcade.draw_text("🍅 Помидор - 1💰", SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 + 70, arcade.color.WHITE, 14)
            arcade.draw_text("Нажми T", SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 + 45, arcade.color.GRAY, 12)

            arcade.draw_text("🥬 Капуста - 2💰", SCREEN_WIDTH // 2 + 20, SCREEN_HEIGHT // 2 + 70, arcade.color.WHITE, 14)
            arcade.draw_text("Нажми C", SCREEN_WIDTH // 2 + 20, SCREEN_HEIGHT // 2 + 45, arcade.color.GRAY, 12)

            arcade.draw_text("🥕 Морковь - 3💰", SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 + 10, arcade.color.WHITE, 14)
            arcade.draw_text("Нажми V", SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 15, arcade.color.GRAY, 12)

            arcade.draw_text("🫒 Свекла - 5💰", SCREEN_WIDTH // 2 + 20, SCREEN_HEIGHT // 2 + 10, arcade.color.WHITE, 14)
            arcade.draw_text("Нажми B", SCREEN_WIDTH // 2 + 20, SCREEN_HEIGHT // 2 - 15, arcade.color.GRAY, 12)

            arcade.draw_text(f"Ваши монеты: {self.money}💰", SCREEN_WIDTH // 2 - 70, SCREEN_HEIGHT // 2 - 70,
                             arcade.color.YELLOW, 14)
            arcade.draw_text("Q - закрыть", SCREEN_WIDTH // 2 - 50, SCREEN_HEIGHT // 2 - 110, arcade.color.WHITE, 14)

        # Сообщение
        if self.message and time.time() - self.message_time < 3:
            arcade.draw_lrbt_rectangle_filled(
                SCREEN_WIDTH // 2 - 200, SCREEN_WIDTH // 2 + 200,
                70, 120,
                (0, 0, 0, 200)
            )
            arcade.draw_text(self.message, SCREEN_WIDTH // 2 - 150, 85, arcade.color.YELLOW, 16, width=300,
                             align="center")

    def on_update(self, delta_time):
        if not self.start_screen.is_finished():
            return

        # Движение только WASD
        move_x, move_y = 0, 0
        if arcade.key.A in self.keys_pressed:
            move_x = -self.player_speed
        if arcade.key.D in self.keys_pressed:
            move_x = self.player_speed
        if arcade.key.W in self.keys_pressed:
            move_y = self.player_speed
        if arcade.key.S in self.keys_pressed:
            move_y = -self.player_speed

        new_x = self.player_x + move_x
        new_y = self.player_y + move_y

        # Столкновение с NPC
        dist_to_npc = ((new_x - self.npc_x) ** 2 + (new_y - self.npc_y) ** 2) ** 0.5
        if dist_to_npc < 50:
            move_x, move_y = 0, 0

        self.player_x += move_x
        self.player_y += move_y

        current_time = time.time()

        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                tile = self.soil_tiles[x][y]
                if tile.crop:
                    tile.crop.update()
                tile.update(current_time)

    def on_key_press(self, key, modifiers):
        if not self.start_screen.is_finished():
            return

        self.keys_pressed.add(key)

        # F11 для полноэкранного режима
        if key == arcade.key.F11:
            self.set_fullscreen(not self.fullscreen)
            self.show_message("Полноэкранный режим" if self.fullscreen else "Оконный режим")

        # ESC закрывает меню
        if key == arcade.key.ESCAPE:
            if self.seed_menu:
                self.seed_menu = None
                self.show_message("Меню закрыто")
            elif self.shop_open:
                self.shop_open = False
                self.show_message("Магазин закрыт")
            return

        # Управление инструментами
        if not self.shop_open and not self.seed_menu:
            if key == arcade.key.KEY_1:
                self.selected_tool = "hoe"
                self.show_message("Выбрана лопата")
            elif key == arcade.key.KEY_2:
                self.selected_tool = "water"
                self.show_message("Выбрана лейка")
            elif key == arcade.key.KEY_3:
                # Открыть меню выбора семян
                self.seed_menu = SeedMenu(self.player_x, self.player_y - 50)
                self.seed_menu.update_seed_counts(self.seeds)
                self.show_message("Выберите семена (↑↓ ENTER)")
            elif key == arcade.key.F:
                self.end_day()
                self.save_game()

        # Навигация в меню семян
        if self.seed_menu:
            if key == arcade.key.UP:
                self.seed_menu.move_selection(-1)
            elif key == arcade.key.DOWN:
                self.seed_menu.move_selection(1)
            elif key == arcade.key.ENTER:
                selected = self.seed_menu.get_selected_seed()
                if selected:
                    self.selected_seed = selected
                    self.seed_menu = None
                    self.show_message(f"Выбраны семена: {selected}")
                else:
                    self.show_message("Нет семян этого типа!")

        # Взаимодействие с ларьком E
        if key == arcade.key.E:
            dist_to_npc = ((self.player_x - self.npc_x) ** 2 + (self.player_y - self.npc_y) ** 2) ** 0.5
            if dist_to_npc < self.npc_radius:
                # Открыть магазин
                if not self.shop_open:
                    self.shop_open = True
                    self.show_message("Магазин открыт")
                else:
                    self.shop_open = False
                    self.show_message("Магазин закрыт")
                return

            # Если не у магазина - попробовать посадить или собрать
            if not self.shop_open and not self.seed_menu:
                self.interact_with_tile()

        # Закрыть магазин Q
        if key == arcade.key.Q:
            self.shop_open = False
            self.show_message("Магазин закрыт")

        # Покупки в магазине
        if self.shop_open:
            if key == arcade.key.T and self.money >= 1:
                self.money -= 1
                self.seeds["tomato"] += 1
                self.show_message("Куплен помидор")
            elif key == arcade.key.C and self.money >= 2:
                self.money -= 2
                self.seeds["cabbage"] += 1
                self.show_message("Куплена капуста")
            elif key == arcade.key.V and self.money >= 3:
                self.money -= 3
                self.seeds["carrot"] += 1
                self.show_message("Куплена морковь")
            elif key == arcade.key.B and self.money >= 5:
                self.money -= 5
                self.seeds["beet"] += 1
                self.show_message("Куплена свекла")

    def on_key_release(self, key, modifiers):
        if key in self.keys_pressed:
            self.keys_pressed.remove(key)

    def on_mouse_press(self, x, y, button, modifiers):
        if not self.start_screen.is_finished() or self.shop_open or self.seed_menu:
            return

        # Использование инструментов
        self.use_tool()

    def interact_with_tile(self):
        """Взаимодействие с грядкой (посадка или сбор)"""
        grid_x = int((self.player_x - GRID_OFFSET_X) // CELL_SIZE)
        grid_y = int((self.player_y - GRID_OFFSET_Y) // CELL_SIZE)

        if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT:
            tile = self.soil_tiles[grid_x][grid_y]

            # Если есть готовый урожай - собираем
            if tile.crop and tile.crop.is_mature:
                self.harvest_crop()
            # Если грядка вскопана и нет растения - сажаем выбранное семя
            elif tile.is_tilled and not tile.crop:
                self.plant_seed_at_tile(grid_x, grid_y)
            else:
                self.show_message("Здесь нельзя посадить")

    def plant_seed_at_tile(self, grid_x, grid_y):
        """Посадка семени в конкретную грядку"""
        tile = self.soil_tiles[grid_x][grid_y]

        if not tile.is_tilled:
            self.show_message("Сначала вскопайте землю!")
            return

        if tile.crop:
            self.show_message("Здесь уже растет растение!")
            return

        if self.energy <= 0:
            self.show_message("Нет энергии!")
            return

        if self.seeds[self.selected_seed] <= 0:
            self.show_message(f"Нет семян {self.selected_seed}!")
            return

        # Сажаем
        rarity = self.get_rarity()
        growth_time = self.crop_data[self.selected_seed]["growth"]
        tile.crop = Crop(self.selected_seed, rarity["mult"], rarity["name"], growth_time)
        self.seeds[self.selected_seed] -= 1
        self.energy -= 1

        self.show_message(f"Посажен {rarity['name']} {self.selected_seed}!")

    def end_day(self):
        self.energy = 100
        self.day += 1
        self.show_message(f"День {self.day}")

        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                self.soil_tiles[x][y].is_watered = False

    def harvest_crop(self):
        grid_x = int((self.player_x - GRID_OFFSET_X) // CELL_SIZE)
        grid_y = int((self.player_y - GRID_OFFSET_Y) // CELL_SIZE)

        if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT:
            tile = self.soil_tiles[grid_x][grid_y]
            if tile.crop and tile.crop.is_mature and self.energy > 0:
                crop_type, mult = tile.crop.harvest()
                base_price = self.crop_data[crop_type]["sell"]
                earned = int(base_price * mult)

                self.money += earned
                self.energy -= 1

                self.stats[crop_type] += 1
                if tile.crop.rarity_name != "normal":
                    self.stats[tile.crop.rarity_name] += 1

                self.show_message(f"Собран {tile.crop.rarity_name} {crop_type}! +{earned}💰")

                if tile.crop.harvests_left <= 0:
                    tile.crop = None

    def use_tool(self):
        if self.energy <= 0:
            self.show_message("Нет энергии!")
            return

        grid_x = int((self.player_x - GRID_OFFSET_X) // CELL_SIZE)
        grid_y = int((self.player_y - GRID_OFFSET_Y) // CELL_SIZE)

        if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT:
            tile = self.soil_tiles[grid_x][grid_y]

            if self.selected_tool == "hoe":
                if not tile.is_tilled:
                    tile.is_tilled = True
                    tile.time_tilled = time.time()
                    self.energy -= 1
                    self.show_message("Земля вскопана")
                else:
                    self.show_message("Земля уже вскопана")

            elif self.selected_tool == "water":
                if tile.is_tilled:
                    if not tile.is_watered:
                        tile.is_watered = True
                        self.energy -= 1
                        self.show_message("Грядка полита")
                    else:
                        self.show_message("Грядка уже полита")
                else:
                    self.show_message("Сначала вскопайте землю!")


def main():
    game = FermerGame()
    arcade.run()


if __name__ == "__main__":
    main()