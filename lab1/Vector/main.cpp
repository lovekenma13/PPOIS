/**
 * @file main.cpp
 * @brief Консольное меню для проверки класса Vector.
 *
 * Интерфейс использует только публичный API класса Vector и ничего не
 * знает о его внутреннем устройстве.
 */
#include <cstddef>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "Vector.h"

#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif

namespace {

constexpr std::size_t kExitChoice = 0;
constexpr std::size_t kInvalidChoice = std::numeric_limits<std::size_t>::max();
constexpr const char* kVectorFormatHint = " в формате (x1, y1, z1) -> (x2, y2, z2): ";

/// @brief Два вектора, с которыми работает пользователь.
struct VectorSession {
    Vector first;   ///< Вектор A.
    Vector second;  ///< Вектор B.
};

/// @brief Обработчик пункта меню.
using MenuAction = void (*)(VectorSession&);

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

/// @brief Запрашивает у пользователя вектор. @throw std::invalid_argument при неверном формате.
Vector readVector(const std::string& name) {
    std::istringstream input(readLine("Введите вектор " + name + kVectorFormatHint));
    Vector vector;
    if (!(input >> vector)) {
        throw std::invalid_argument("Неверный формат вектора");
    }
    return vector;
}

/// @brief Запрашивает число. @throw std::invalid_argument, если введено не число.
double readNumber(const std::string& prompt) {
    try {
        return std::stod(readLine(prompt));
    } catch (const std::logic_error&) {
        throw std::invalid_argument("Введите число");
    }
}

/// @brief Пункт меню: задать вектор A.
void assignFirst(VectorSession& session) {
    session.first = readVector("A");
}

/// @brief Пункт меню: задать вектор B.
void assignSecond(VectorSession& session) {
    session.second = readVector("B");
}

/// @brief Пункт меню: показать координаты концов векторов.
void showVectors(VectorSession& session) {
    std::cout << "A = " << session.first << '\n';
    std::cout << "B = " << session.second << '\n';
}

/// @brief Пункт меню: показать длины векторов.
void showLengths(VectorSession& session) {
    std::cout << "|A| = " << session.first.length() << '\n';
    std::cout << "|B| = " << session.second.length() << '\n';
}

/// @brief Пункт меню: сложение A + B.
void showSum(VectorSession& session) {
    std::cout << "A + B = " << (session.first + session.second) << '\n';
}

/// @brief Пункт меню: вычитание A - B.
void showDifference(VectorSession& session) {
    std::cout << "A - B = " << (session.first - session.second) << '\n';
}

/// @brief Пункт меню: векторное произведение A * B.
void showCrossProduct(VectorSession& session) {
    std::cout << "A x B = " << (session.first * session.second) << '\n';
}

/// @brief Пункт меню: произведение вектора A на число.
void showScaled(VectorSession& session) {
    const double factor = readNumber("Введите число-множитель: ");
    std::cout << "A * число = " << (session.first * factor) << '\n';
}

/// @brief Пункт меню: деление вектора A на число.
void showQuotient(VectorSession& session) {
    const double divisor = readNumber("Введите число-делитель: ");
    std::cout << "A / число = " << (session.first / divisor) << '\n';
}

/// @brief Пункт меню: косинус угла между A и B.
void showCosine(VectorSession& session) {
    std::cout << "cos(A, B) = " << session.first.cosineBetween(session.second) << '\n';
}

/// @brief Пункт меню: сравнение A и B по длине и на равенство.
void showComparison(VectorSession& session) {
    const Vector& first = session.first;
    const Vector& second = session.second;
    std::cout << "|A| >  |B|: " << yesNo(first > second) << '\n';
    std::cout << "|A| >= |B|: " << yesNo(first >= second) << '\n';
    std::cout << "|A| <  |B|: " << yesNo(first < second) << '\n';
    std::cout << "|A| <= |B|: " << yesNo(first <= second) << '\n';
    std::cout << "A == B: " << yesNo(first == second) << '\n';
}

/// @brief Возвращает таблицу пунктов меню.
const std::vector<MenuItem>& menuItems() {
    static const std::vector<MenuItem> items = {
        {"Задать вектор A", assignFirst},
        {"Задать вектор B", assignSecond},
        {"Показать координаты концов A и B", showVectors},
        {"Длины A и B", showLengths},
        {"Сумма A + B", showSum},
        {"Разность A - B", showDifference},
        {"Векторное произведение A * B", showCrossProduct},
        {"Произведение A на число", showScaled},
        {"Деление A на число", showQuotient},
        {"Косинус угла между A и B", showCosine},
        {"Сравнение A и B", showComparison},
    };
    return items;
}

/// @brief Печатает меню.
void printMenu() {
    const std::vector<MenuItem>& items = menuItems();
    std::cout << "\n=== Вектор ===\n";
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
void executeChoice(std::size_t choice, VectorSession& session) {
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
void runMenu(VectorSession& session) {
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
    VectorSession session;
    runMenu(session);
    return 0;
}