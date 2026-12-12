/**
 * @file Vector.cpp
 * @brief Реализация класса Vector.
 */
#include "Vector.h"

#include <algorithm>
#include <cmath>
#include <istream>
#include <ostream>
#include <stdexcept>

namespace {

constexpr double kMinCosine = -1.0;
constexpr double kMaxCosine = 1.0;
constexpr char kOpenBracket = '(';
constexpr char kCloseBracket = ')';
constexpr char kSeparator = ',';
constexpr char kArrowTail = '-';
constexpr char kArrowHead = '>';
constexpr const char* kArrowText = " -> ";

/// @brief Проверяет, что два числа равны с допуском Vector::kEpsilon.
bool nearlyEqual(double left, double right) {
    return std::fabs(left - right) <= Vector::kEpsilon;
}

/// @brief Проверяет покоординатное равенство двух точек.
bool pointsEqual(const Point3D& left, const Point3D& right) {
    return nearlyEqual(left.x, right.x) && nearlyEqual(left.y, right.y) && nearlyEqual(left.z, right.z);
}

/// @brief Покоординатная сумма.
Point3D add(const Point3D& left, const Point3D& right) {
    return {left.x + right.x, left.y + right.y, left.z + right.z};
}

/// @brief Покоординатная разность.
Point3D subtract(const Point3D& left, const Point3D& right) {
    return {left.x - right.x, left.y - right.y, left.z - right.z};
}

/// @brief Умножение всех координат на число.
Point3D scale(const Point3D& point, double factor) {
    return {point.x * factor, point.y * factor, point.z * factor};
}

/// @brief Деление всех координат на число.
Point3D divide(const Point3D& point, double divisor) {
    return {point.x / divisor, point.y / divisor, point.z / divisor};
}

/// @brief Скалярное произведение двух наборов компонент.
double dotProduct(const Point3D& left, const Point3D& right) {
    return left.x * right.x + left.y * right.y + left.z * right.z;
}

/// @brief Векторное произведение двух наборов компонент.
Point3D crossProduct(const Point3D& left, const Point3D& right) {
    return {left.y * right.z - left.z * right.y,
            left.z * right.x - left.x * right.z,
            left.x * right.y - left.y * right.x};
}

/// @brief Записывает точку в поток в формате `(x, y, z)`.
void writePoint(std::ostream& out, const Point3D& point) {
    out << kOpenBracket << point.x << kSeparator << ' ' << point.y << kSeparator << ' ' << point.z << kCloseBracket;
}

/// @brief Считывает один непробельный символ и сравнивает его с ожидаемым.
bool expectSymbol(std::istream& in, char expected) {
    char actual{};
    return (in >> actual) && actual == expected;
}

/**
 * @brief Читает точку в формате `(x, y, z)`.
 * @return true, если точка прочитана; иначе @p point не изменяется.
 */
bool readPoint(std::istream& in, Point3D& point) {
    Point3D parsed;
    const bool succeeded = expectSymbol(in, kOpenBracket) && (in >> parsed.x)
        && expectSymbol(in, kSeparator) && (in >> parsed.y)
        && expectSymbol(in, kSeparator) && (in >> parsed.z)
        && expectSymbol(in, kCloseBracket);
    if (succeeded) {
        point = parsed;
    }
    return succeeded;
}

/// @brief Проверяет, что длина первого вектора меньше длины второго с учётом допуска.
bool isShorter(const Vector& lhs, const Vector& rhs) {
    return rhs.length() - lhs.length() > Vector::kEpsilon;
}

}  // namespace

Vector::Vector(const Point3D& start, const Point3D& end) : start_(start), end_(end) {}

Point3D Vector::getStart() const {
    return start_;
}

Point3D Vector::getEnd() const {
    return end_;
}

Point3D Vector::displacement() const {
    return subtract(end_, start_);
}

double Vector::length() const {
    const Point3D components = displacement();
    return std::sqrt(dotProduct(components, components));
}

bool Vector::isZeroLength() const {
    return length() <= kEpsilon;
}

void Vector::setDisplacement(const Point3D& components) {
    end_ = add(start_, components);
}

double Vector::cosineBetween(const Vector& other) const {
    if (isZeroLength() || other.isZeroLength()) {
        throw std::domain_error("Косинус угла не определён для нулевого вектора");
    }
    const double dot = dotProduct(displacement(), other.displacement());
    const double cosine = dot / (length() * other.length());
    return std::clamp(cosine, kMinCosine, kMaxCosine);
}

Vector& Vector::operator+=(const Vector& other) {
    setDisplacement(add(displacement(), other.displacement()));
    return *this;
}

Vector& Vector::operator-=(const Vector& other) {
    setDisplacement(subtract(displacement(), other.displacement()));
    return *this;
}

Vector& Vector::operator*=(const Vector& other) {
    setDisplacement(crossProduct(displacement(), other.displacement()));
    return *this;
}

Vector& Vector::operator*=(double factor) {
    setDisplacement(scale(displacement(), factor));
    return *this;
}

Vector& Vector::operator/=(double divisor) {
    if (std::fabs(divisor) <= kEpsilon) {
        throw std::invalid_argument("Деление вектора на ноль");
    }
    setDisplacement(divide(displacement(), divisor));
    return *this;
}

Vector operator+(Vector lhs, const Vector& rhs) {
    lhs += rhs;
    return lhs;
}

Vector operator-(Vector lhs, const Vector& rhs) {
    lhs -= rhs;
    return lhs;
}

Vector operator*(Vector lhs, const Vector& rhs) {
    lhs *= rhs;
    return lhs;
}

Vector operator*(Vector lhs, double factor) {
    lhs *= factor;
    return lhs;
}

Vector operator*(double factor, Vector rhs) {
    rhs *= factor;
    return rhs;
}

Vector operator/(Vector lhs, double divisor) {
    lhs /= divisor;
    return lhs;
}

bool operator==(const Vector& lhs, const Vector& rhs) {
    return pointsEqual(lhs.getStart(), rhs.getStart()) && pointsEqual(lhs.getEnd(), rhs.getEnd());
}

bool operator!=(const Vector& lhs, const Vector& rhs) {
    return !(lhs == rhs);
}

bool operator<(const Vector& lhs, const Vector& rhs) {
    return isShorter(lhs, rhs);
}

bool operator>(const Vector& lhs, const Vector& rhs) {
    return isShorter(rhs, lhs);
}

bool operator<=(const Vector& lhs, const Vector& rhs) {
    return !isShorter(rhs, lhs);
}

bool operator>=(const Vector& lhs, const Vector& rhs) {
    return !isShorter(lhs, rhs);
}

std::ostream& operator<<(std::ostream& out, const Vector& vector) {
    writePoint(out, vector.getStart());
    out << kArrowText;
    writePoint(out, vector.getEnd());
    return out;
}

std::istream& operator>>(std::istream& in, Vector& vector) {
    Point3D start;
    Point3D end;
    const bool succeeded = readPoint(in, start) && expectSymbol(in, kArrowTail)
        && expectSymbol(in, kArrowHead) && readPoint(in, end);
    if (succeeded) {
        vector = Vector(start, end);
    } else {
        in.setstate(std::ios::failbit);
    }
    return in;
}