/**
 * @file Set.h
 * @brief Объявление классов Element и Set — неориентированного канторовского множества.
 *
 * Элементы множества не повторяются и не упорядочены. Элементом может быть
 * как атом (строка, например `a`), так и другое множество.
 */
#ifndef SET_H
#define SET_H

#include <cstddef>
#include <iosfwd>
#include <memory>
#include <string>
#include <vector>

class Set;

/**
 * @brief Элемент множества: атом (непустая строка) или вложенное множество.
 *
 * Вложенное множество хранится как неизменяемый общий объект, поэтому
 * копирование элемента дёшево и безопасно (правило нуля).
 * Конструкторы неявные намеренно: так в методы Set можно передавать
 * `"a"`, `std::string` или `Set` напрямую.
 */
class Element {
public:
    /**
     * @brief Создаёт элемент-атом.
     * @param atom Имя атома: непустое, без пробелов по краям и без символов `{`, `}`, `,`.
     * @throw std::invalid_argument Если имя атома недопустимо.
     */
    Element(const std::string& atom);

    /// @brief Создаёт элемент-атом из C-строки. @throw std::invalid_argument при недопустимом имени.
    Element(const char* atom);

    /// @brief Создаёт элемент — вложенное множество.
    Element(const Set& set);

    /// @brief Конструктор копирования.
    Element(const Element& other) = default;

    /// @brief Присваивание копированием.
    Element& operator=(const Element& other) = default;

    /// @brief Деструктор.
    ~Element() = default;

    /**
     * @brief Разбирает элемент из строки: `{...}` — множество, иначе атом.
     * @throw std::invalid_argument При ошибке разбора.
     */
    static Element fromString(const std::string& text);

    /// @brief Проверяет, является ли элемент множеством.
    bool isSet() const;

    /// @brief Возвращает имя атома. @throw std::logic_error Если элемент — множество.
    const std::string& getAtom() const;

    /// @brief Возвращает вложенное множество. @throw std::logic_error Если элемент — атом.
    const Set& getSet() const;

    /// @brief Текстовое представление элемента.
    std::string toString() const;

    /// @brief Равенство элементов: атомы — по имени, множества — как множества.
    bool operator==(const Element& other) const;

    /// @brief Неравенство элементов.
    bool operator!=(const Element& other) const;

private:
    std::string atom_;                 ///< Имя атома (пусто для вложенного множества).
    std::shared_ptr<const Set> set_;   ///< Вложенное множество (nullptr для атома).
};

/**
 * @brief Неориентированное канторовское множество.
 *
 * Дубликаты не добавляются, порядок элементов не учитывается при сравнении.
 * Класс не владеет внешними ресурсами, поэтому копирование и освобождение
 * выполняются стандартными средствами.
 */
class Set {
public:
    /// Наибольшая мощность множества, для которой разрешено строить булеан.
    static constexpr std::size_t kMaxPowerSetCardinality = 16;

    /// @brief Создаёт пустое множество.
    Set() = default;

    /// @brief Конструктор копирования.
    Set(const Set& other) = default;

    /// @brief Присваивание копированием.
    Set& operator=(const Set& other) = default;

    /// @brief Деструктор.
    ~Set() = default;

    /**
     * @brief Формирует множество из строки, например `{a, b, {a, b}, {}, {a, {c}}}`.
     * @throw std::invalid_argument Если строка не соответствует формату.
     */
    static Set fromString(const std::string& text);

    /// @brief Проверка на пустое множество.
    bool isEmpty() const;

    /// @brief Мощность множества (число элементов).
    std::size_t cardinality() const;

    /**
     * @brief Добавляет элемент.
     * @return true, если элемент добавлен; false, если он уже был в множестве.
     */
    bool add(const Element& element);

    /**
     * @brief Удаляет элемент.
     * @return true, если элемент был удалён; false, если его не было.
     */
    bool remove(const Element& element);

    /// @brief Проверка принадлежности элемента множеству.
    bool contains(const Element& element) const;

    /// @brief Проверка принадлежности элемента множеству (операция `[]`).
    bool operator[](const Element& element) const;

    /**
     * @brief Строит булеан — множество всех подмножеств.
     * @throw std::length_error Если мощность больше kMaxPowerSetCardinality.
     */
    Set powerSet() const;

    /// @brief Текстовое представление вида `{a, b, {c}}`.
    std::string toString() const;

    /// @brief Объединение: добавляет все элементы @p other.
    Set& operator+=(const Set& other);

    /// @brief Пересечение: оставляет только элементы, принадлежащие @p other.
    Set& operator*=(const Set& other);

    /// @brief Разность: удаляет элементы, принадлежащие @p other.
    Set& operator-=(const Set& other);

    /// @brief Равенство множеств (без учёта порядка элементов).
    bool operator==(const Set& other) const;

    /// @brief Неравенство множеств.
    bool operator!=(const Set& other) const;

private:
    /// @brief Проверяет, что все элементы @p other принадлежат этому множеству.
    bool containsAllOf(const Set& other) const;

    /// @brief Оставляет элементы, принадлежность которых @p other совпадает с @p keepMembers.
    void filterByMembership(const Set& other, bool keepMembers);

    /// @brief Строит подмножество из элементов, чьи биты установлены в @p mask.
    Set subsetByMask(std::size_t mask) const;

    std::vector<Element> elements_;  ///< Элементы без повторений.
};

/// @brief Объединение двух множеств.
Set operator+(Set lhs, const Set& rhs);

/// @brief Пересечение двух множеств.
Set operator*(Set lhs, const Set& rhs);

/// @brief Разность двух множеств.
Set operator-(Set lhs, const Set& rhs);

/// @brief Записывает множество в поток в виде `{a, b, {c}}`.
std::ostream& operator<<(std::ostream& out, const Set& set);

/**
 * @brief Читает множество из потока (одно выражение в фигурных скобках).
 *
 * При ошибке формата у потока выставляется failbit, а множество не изменяется.
 */
std::istream& operator>>(std::istream& in, Set& set);

#endif  // SET_H