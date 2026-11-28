/**
 * @file Set.cpp
 * @brief Реализация классов Element и Set.
 */
#include "Set.h"

#include <algorithm>
#include <istream>
#include <ostream>
#include <stdexcept>

namespace {

constexpr char kOpenBrace = '{';
constexpr char kCloseBrace = '}';
constexpr char kSeparator = ',';
constexpr const char* kSeparatorText = ", ";
constexpr const char* kWhitespace = " \t\r\n";
constexpr std::size_t kSingleBit = 1;
constexpr int kDepthStep = 1;

/// @brief Проверяет, является ли символ разделителем синтаксиса множества.
bool isDelimiter(char symbol) {
    return symbol == kOpenBrace || symbol == kCloseBrace || symbol == kSeparator;
}

/// @brief Удаляет пробельные символы по краям строки.
std::string trim(const std::string& text) {
    const std::size_t first = text.find_first_not_of(kWhitespace);
    if (first == std::string::npos) {
        return std::string();
    }
    const std::size_t last = text.find_last_not_of(kWhitespace);
    return text.substr(first, last - first + 1);
}

/// @brief Проверяет допустимость имени атома.
bool isValidAtom(const std::string& atom) {
    return !atom.empty() && atom == trim(atom) && std::none_of(atom.begin(), atom.end(), isDelimiter);
}

/// @brief Рекурсивный разбор строки вида `{a, {b}, {}}`.
class Parser {
public:
    /// @brief Создаёт разборщик для строки @p text.
    explicit Parser(const std::string& text) : text_(text) {}

    /// @brief Разбирает всю строку как одно множество. @throw std::invalid_argument при ошибке.
    Set parse() {
        Set result = parseSet();
        skipWhitespace();
        if (position_ != text_.size()) {
            fail("лишние символы после закрывающей скобки");
        }
        return result;
    }

private:
    /// @brief Разбирает множество `{...}`.
    Set parseSet() {
        expect(kOpenBrace);
        Set result;
        skipWhitespace();
        if (!consume(kCloseBrace)) {
            parseElements(result);
            expect(kCloseBrace);
        }
        return result;
    }

    /// @brief Разбирает список элементов, разделённых запятыми.
    void parseElements(Set& target) {
        do {
            target.add(parseElement());
            skipWhitespace();
        } while (consume(kSeparator));
    }

    /// @brief Разбирает один элемент: вложенное множество или атом.
    Element parseElement() {
        skipWhitespace();
        if (position_ < text_.size() && text_[position_] == kOpenBrace) {
            return Element(parseSet());
        }
        return Element(parseAtom());
    }

    /// @brief Разбирает имя атома до ближайшего разделителя.
    std::string parseAtom() {
        const std::size_t begin = position_;
        while (position_ < text_.size() && !isDelimiter(text_[position_])) {
            ++position_;
        }
        const std::string atom = trim(text_.substr(begin, position_ - begin));
        if (atom.empty()) {
            fail("ожидался элемент множества");
        }
        return atom;
    }

    /// @brief Пропускает пробельные символы.
    void skipWhitespace() {
        const std::size_t next = text_.find_first_not_of(kWhitespace, position_);
        position_ = (next == std::string::npos) ? text_.size() : next;
    }

    /// @brief Если следующий символ равен @p symbol, пропускает его и возвращает true.
    bool consume(char symbol) {
        if (position_ < text_.size() && text_[position_] == symbol) {
            ++position_;
            return true;
        }
        return false;
    }

    /// @brief Требует символ @p symbol (после пробелов). @throw std::invalid_argument иначе.
    void expect(char symbol) {
        skipWhitespace();
        if (!consume(symbol)) {
            fail(std::string("ожидался символ '") + symbol + "'");
        }
    }

    /// @brief Бросает исключение с указанием позиции ошибки.
    [[noreturn]] void fail(const std::string& message) const {
        throw std::invalid_argument("Ошибка разбора множества, позиция " + std::to_string(position_) + ": " + message);
    }

    std::string text_;           ///< Разбираемая строка.
    std::size_t position_{0};    ///< Текущая позиция разбора.
};

/// @brief Изменение глубины вложенности скобок для символа.
int braceDelta(char symbol) {
    if (symbol == kOpenBrace) {
        return kDepthStep;
    }
    if (symbol == kCloseBrace) {
        return -kDepthStep;
    }
    return 0;
}

/**
 * @brief Читает из потока текст до закрытия внешней скобки.
 * @return true, если прочитан сбалансированный фрагмент (или не-скобочный символ).
 */
bool readBalancedText(std::istream& in, std::string& text) {
    int depth = 0;
    char symbol{};
    in >> std::ws;
    while (in.get(symbol)) {
        text.push_back(symbol);
        depth += braceDelta(symbol);
        if (depth <= 0) {
            return depth == 0;
        }
    }
    return false;
}

}  // namespace

Element::Element(const std::string& atom) : atom_(atom) {
    if (!isValidAtom(atom_)) {
        throw std::invalid_argument("Недопустимое имя атома: \"" + atom + "\"");
    }
}

Element::Element(const char* atom) : Element(std::string(atom != nullptr ? atom : "")) {}

Element::Element(const Set& set) : set_(std::make_shared<const Set>(set)) {}

Element Element::fromString(const std::string& text) {
    const std::string trimmed = trim(text);
    if (!trimmed.empty() && trimmed.front() == kOpenBrace) {
        return Element(Set::fromString(trimmed));
    }
    return Element(trimmed);
}

bool Element::isSet() const {
    return set_ != nullptr;
}

const std::string& Element::getAtom() const {
    if (isSet()) {
        throw std::logic_error("Элемент является множеством, а не атомом");
    }
    return atom_;
}

const Set& Element::getSet() const {
    if (!isSet()) {
        throw std::logic_error("Элемент является атомом, а не множеством");
    }
    return *set_;
}

std::string Element::toString() const {
    return isSet() ? set_->toString() : atom_;
}

bool Element::operator==(const Element& other) const {
    if (isSet() != other.isSet()) {
        return false;
    }
    return isSet() ? (*set_ == *other.set_) : (atom_ == other.atom_);
}

bool Element::operator!=(const Element& other) const {
    return !(*this == other);
}

Set Set::fromString(const std::string& text) {
    return Parser(text).parse();
}

bool Set::isEmpty() const {
    return elements_.empty();
}

std::size_t Set::cardinality() const {
    return elements_.size();
}

bool Set::contains(const Element& element) const {
    return std::find(elements_.begin(), elements_.end(), element) != elements_.end();
}

bool Set::operator[](const Element& element) const {
    return contains(element);
}

bool Set::add(const Element& element) {
    if (contains(element)) {
        return false;
    }
    elements_.push_back(element);
    return true;
}

bool Set::remove(const Element& element) {
    const auto position = std::find(elements_.begin(), elements_.end(), element);
    if (position == elements_.end()) {
        return false;
    }
    elements_.erase(position);
    return true;
}

Set Set::subsetByMask(std::size_t mask) const {
    Set subset;
    for (std::size_t index = 0; index < elements_.size(); ++index) {
        if ((mask >> index) & kSingleBit) {
            subset.elements_.push_back(elements_[index]);
        }
    }
    return subset;
}

Set Set::powerSet() const {
    if (elements_.size() > kMaxPowerSetCardinality) {
        throw std::length_error("Множество слишком велико для построения булеана");
    }
    Set result;
    const std::size_t subsetCount = kSingleBit << elements_.size();
    for (std::size_t mask = 0; mask < subsetCount; ++mask) {
        result.elements_.push_back(Element(subsetByMask(mask)));
    }
    return result;
}

std::string Set::toString() const {
    std::string text{kOpenBrace};
    for (std::size_t index = 0; index < elements_.size(); ++index) {
        if (index > 0) {
            text += kSeparatorText;
        }
        text += elements_[index].toString();
    }
    text += kCloseBrace;
    return text;
}

Set& Set::operator+=(const Set& other) {
    for (const Element& element : other.elements_) {
        add(element);
    }
    return *this;
}

void Set::filterByMembership(const Set& other, bool keepMembers) {
    const Set snapshot(other);
    const auto isDropped = [&snapshot, keepMembers](const Element& element) {
        return snapshot.contains(element) != keepMembers;
    };
    elements_.erase(std::remove_if(elements_.begin(), elements_.end(), isDropped), elements_.end());
}

Set& Set::operator*=(const Set& other) {
    filterByMembership(other, true);
    return *this;
}

Set& Set::operator-=(const Set& other) {
    filterByMembership(other, false);
    return *this;
}

bool Set::containsAllOf(const Set& other) const {
    return std::all_of(other.elements_.begin(), other.elements_.end(),
                       [this](const Element& element) { return contains(element); });
}

bool Set::operator==(const Set& other) const {
    return cardinality() == other.cardinality() && containsAllOf(other);
}

bool Set::operator!=(const Set& other) const {
    return !(*this == other);
}

Set operator+(Set lhs, const Set& rhs) {
    lhs += rhs;
    return lhs;
}

Set operator*(Set lhs, const Set& rhs) {
    lhs *= rhs;
    return lhs;
}

Set operator-(Set lhs, const Set& rhs) {
    lhs -= rhs;
    return lhs;
}

std::ostream& operator<<(std::ostream& out, const Set& set) {
    return out << set.toString();
}

std::istream& operator>>(std::istream& in, Set& set) {
    std::string text;
    if (!readBalancedText(in, text)) {
        in.setstate(std::ios::failbit);
        return in;
    }
    try {
        set = Set::fromString(text);
    } catch (const std::invalid_argument&) {
        in.setstate(std::ios::failbit);
    }
    return in;
}