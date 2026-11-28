/**
 * @file Vector.h
 * @brief Объявление класса Vector — вектора в трёхмерном пространстве.
 *
 * Вектор задаётся координатами двух концов: начала и конца.
 */
#ifndef VECTOR_H
#define VECTOR_H

#include <iosfwd>

/**
 * @brief Точка трёхмерного пространства (либо набор из трёх компонент вектора).
 */
struct Point3D {
    double x{0.0};  ///< Координата по оси X.
    double y{0.0};  ///< Координата по оси Y.
    double z{0.0};  ///< Координата по оси Z.
};

/**
 * @brief Вектор в трёхмерном пространстве, заданный координатами концов.
 *
 * Все арифметические операции работают с «свободной» частью вектора
 * (разностью конца и начала). Результат всегда откладывается от начала
 * левого операнда, поэтому начало вектора при операциях не меняется.
 *
 * Класс не владеет динамическими ресурсами, поэтому копирование и
 * освобождение выполняются стандартными средствами (правило нуля).
 */
class Vector {
public:
    /// Допуск, с которым сравниваются вещественные числа.
    static constexpr double kEpsilon = 1e-9;

    /// @brief Создаёт нулевой вектор с началом и концом в начале координат.
    Vector() = default;

    /**
     * @brief Создаёт вектор по координатам концов.
     * @param start Координаты начала вектора.
     * @param end Координаты конца вектора.
     */
    Vector(const Point3D& start, const Point3D& end);

    /// @brief Конструктор копирования.
    Vector(const Vector& other) = default;

    /// @brief Присваивание копированием.
    Vector& operator=(const Vector& other) = default;

    /// @brief Деструктор (динамических ресурсов нет).
    ~Vector() = default;

    /// @brief Возвращает координаты начала вектора.
    Point3D getStart() const;

    /// @brief Возвращает координаты конца вектора.
    Point3D getEnd() const;

    /// @brief Возвращает компоненты вектора (конец минус начало).
    Point3D displacement() const;

    /// @brief Вычисляет длину вектора.
    double length() const;

    /**
     * @brief Вычисляет косинус угла между векторами.
     * @param other Второй вектор.
     * @return Значение косинуса в диапазоне [-1; 1].
     * @throw std::domain_error Если один из векторов имеет нулевую длину.
     */
    double cosineBetween(const Vector& other) const;

    /// @brief Прибавляет вектор @p other (сложение компонент).
    Vector& operator+=(const Vector& other);

    /// @brief Вычитает вектор @p other (вычитание компонент).
    Vector& operator-=(const Vector& other);

    /// @brief Заменяет вектор его векторным произведением на @p other.
    Vector& operator*=(const Vector& other);

    /// @brief Умножает вектор на число @p factor.
    Vector& operator*=(double factor);

    /**
     * @brief Делит вектор на число.
     * @param divisor Делитель.
     * @throw std::invalid_argument Если делитель равен нулю.
     */
    Vector& operator/=(double divisor);

private:
    /// @brief Задаёт компоненты вектора, сохраняя его начало.
    void setDisplacement(const Point3D& components);

    /// @brief Проверяет, что длина вектора равна нулю (с допуском kEpsilon).
    bool isZeroLength() const;

    Point3D start_;  ///< Начало вектора.
    Point3D end_;    ///< Конец вектора.
};

/// @brief Сумма двух векторов.
Vector operator+(Vector lhs, const Vector& rhs);

/// @brief Разность двух векторов.
Vector operator-(Vector lhs, const Vector& rhs);

/// @brief Векторное произведение двух векторов.
Vector operator*(Vector lhs, const Vector& rhs);

/// @brief Произведение вектора на число.
Vector operator*(Vector lhs, double factor);

/// @brief Произведение числа на вектор.
Vector operator*(double factor, Vector rhs);

/// @brief Деление вектора на число. @throw std::invalid_argument при делителе, равном нулю.
Vector operator/(Vector lhs, double divisor);

/// @brief Равенство векторов: совпадают и начала, и концы (с допуском Vector::kEpsilon).
bool operator==(const Vector& lhs, const Vector& rhs);

/// @brief Неравенство векторов.
bool operator!=(const Vector& lhs, const Vector& rhs);

/// @brief Длина левого вектора строго меньше длины правого.
bool operator<(const Vector& lhs, const Vector& rhs);

/// @brief Длина левого вектора строго больше длины правого.
bool operator>(const Vector& lhs, const Vector& rhs);

/// @brief Длина левого вектора не больше длины правого.
bool operator<=(const Vector& lhs, const Vector& rhs);

/// @brief Длина левого вектора не меньше длины правого.
bool operator>=(const Vector& lhs, const Vector& rhs);

/**
 * @brief Записывает вектор в поток в формате `(x1, y1, z1) -> (x2, y2, z2)`.
 */
std::ostream& operator<<(std::ostream& out, const Vector& vector);

/**
 * @brief Читает вектор из потока в формате `(x1, y1, z1) -> (x2, y2, z2)`.
 *
 * При ошибке формата у потока выставляется failbit, а вектор не изменяется.
 */
std::istream& operator>>(std::istream& in, Vector& vector);

#endif  // VECTOR_H