/**
 * @file main.cpp
 * @brief Консольное меню для проверки класса Set.
 *
 * Интерфейс использует только публичный API классов Set и Element и ничего
 * не знает об их внутреннем устройстве.
 */
#include <cstddef>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

#include "Set.h"

#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif

namespace {

constexpr std::size_t kExitChoice = 0;
constexpr std::size_t kInvalidChoice = std::numeric_limits<std::size_t>::max();
constexpr const char* kSetFormatHint = " в формате {a, b, {c}, {}}: ";

/// @brief Два множества, с которыми работает пользователь.
struct SetSession {
    Set first;   ///< Множество A.
    Set second;  ///< Множество B.
};

/// @brief Обработчик пункта меню.
using MenuAction = void (*)(SetSession&);

/// @brief Пункт меню: заголовок и обработчик.
struct MenuItem {
    const char* title;  ///< Текст пункта.
    MenuAction action;  ///< Выполняемое действие.
};

/// @brief Включает вывод в UTF-8 в консоли Windows.
void configureConsole() {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
#endif
}

/// @brief Возвращает «да» или «нет» для логического значения.
const char* yesNo(bool value) {
    return value ? "да" : "нет";
}

/// @brief Выводит приглашение и читает строку; при конце ввода возвращает пустую строку.
std::string readLine(const std::string& prompt) {
    std::cout << prompt;
    std::string line;
    std::getline(std::cin, line);
    return line;
}

/// @brief Запрашивает множество. @throw std::invalid_argument при неверном формате.
Set readSet(const std::string& name) {
    return Set::fromString(readLine("Введите множество " + name + kSetFormatHint));
}

/// @brief Запрашивает элемент (атом или множество). @throw std::invalid_argument при ошибке.
Element readElement() {
    return Element::fromString(readLine("Введите элемент (атом или {множество}): "));
}

/// @brief Пункт меню: задать множество A.
void assignFirst(SetSession& session) {
    session.first = readSet("A");
}

/// @brief Пункт меню: задать множество B.
void assignSecond(SetSession& session) {
    session.second = readSet("B");
}

/// @brief Пункт меню: показать множества A и B.
void showSets(SetSession& session) {
    std::cout << "A = " << session.first << '\n';
    std::cout << "B = " << session.second << '\n';
}

/// @brief Пункт меню: пустота и мощность A.
void showEmptinessAndCardinality(SetSession& session) {
    std::cout << "A пусто: " << yesNo(session.first.isEmpty()) << '\n';
    std::cout << "Мощность A: " << session.first.cardinality() << '\n';
}

/// @brief Пункт меню: добавить элемент в A.
void addToFirst(SetSession& session) {
    const bool added = session.first.add(readElement());
    std::cout << (added ? "Элемент добавлен" : "Такой элемент уже есть") << '\n';
    std::cout << "A = " << session.first << '\n';
}

/// @brief Пункт меню: удалить элемент из A.
void removeFromFirst(SetSession& session) {
    const bool removed = session.first.remove(readElement());
    std::cout << (removed ? "Элемент удалён" : "Такого элемента нет") << '\n';
    std::cout << "A = " << session.first << '\n';
}

/// @brief Пункт меню: проверить принадлежность элемента множеству A.
void checkMembership(SetSession& session) {
    const Element element = readElement();
    std::cout << "Элемент принадлежит A: " << yesNo(session.first[element]) << '\n';
}

/// @brief Пункт меню: объединение A и B.
void showUnion(SetSession& session) {
    std::cout << "A + B = " << (session.first + session.second) << '\n';
}

/// @brief Пункт меню: пересечение A и B.
void showIntersection(SetSession& session) {
    std::cout << "A * B = " << (session.first * session.second) << '\n';
}

/// @brief Пункт меню: разность A и B.
void showDifference(SetSession& session) {
    std::cout << "A - B = " << (session.first - session.second) << '\n';
}

/// @brief Пункт меню: булеан множества A.
void showPowerSet(SetSession& session) {
    const Set powerSet = session.first.powerSet();
    std::cout << "Булеан A (" << powerSet.cardinality() << " подмножеств):\n" << powerSet << '\n';
}

/// @brief Пункт меню: сравнение A и B на равенство.
void showEquality(SetSession& session) {
    std::cout << "A == B: " << yesNo(session.first == session.second) << '\n';
}

/// @brief Возвращает таблицу пунктов меню.
const std::vector<MenuItem>& menuItems() {
    static const std::vector<MenuItem> items = {
        {"Задать множество A", assignFirst},
        {"Задать множество B", assignSecond},
        {"Показать A и B", showSets},
        {"Пустота и мощность A", showEmptinessAndCardinality},
        {"Добавить элемент в A", addToFirst},
        {"Удалить элемент из A", removeFromFirst},
        {"Проверить принадлежность элемента множеству A", checkMembership},
        {"Объединение A + B", showUnion},
        {"Пересечение A * B", showIntersection},
        {"Разность A - B", showDifference},
        {"Булеан множества A", showPowerSet},
        {"Сравнить A и B на равенство", showEquality},
    };
    return items;
}

/// @brief Печатает меню.
void printMenu() {
    const std::vector<MenuItem>& items = menuItems();
    std::cout << "\n=== Множество ===\n";
    for (std::size_t index = 0; index < items.size(); ++index) {
        std::cout << index + 1 << ". " << items[index].title << '\n';
    }
    std::cout << kExitChoice << ". Выход\n";
}

/// @brief Читает номер пункта меню. При конце ввода возвращает kExitChoice.
std::size_t readChoice() {
    std::string line;
    std::cout << "Выберите пункт: ";
    if (!std::getline(std::cin, line)) {
        return kExitChoice;
    }
    try {
        return static_cast<std::size_t>(std::stoul(line));
    } catch (const std::logic_error&) {
        return kInvalidChoice;
    }
}

/// @brief Выполняет выбранный пункт, перехватывая ошибки предметной области.
void executeChoice(std::size_t choice, SetSession& session) {
    const std::vector<MenuItem>& items = menuItems();
    if (choice == kExitChoice || choice > items.size()) {
        std::cout << "Нет такого пункта меню\n";
        return;
    }
    try {
        items[choice - 1].action(session);
    } catch (const std::exception& error) {
        std::cout << "Ошибка: " << error.what() << '\n';
    }
}

/// @brief Главный цикл меню.
void runMenu(SetSession& session) {
    bool running = true;
    while (running) {
        printMenu();
        const std::size_t choice = readChoice();
        running = choice != kExitChoice;
        if (running) {
            executeChoice(choice, session);
        }
    }
}

}  // namespace

/// @brief Точка входа в программу.
int main() {
    configureConsole();
    SetSession session;
    runMenu(session);
    return 0;
}