#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

#include <sstream>
#include <stdexcept>
#include <string>

#include "Vector.h"

namespace {

constexpr double kTolerance = 1e-9;
constexpr double kSqrtOfHalf = 0.70710678118654752;
constexpr double kWithinEpsilon = Vector::kEpsilon / 10;
constexpr double kBeyondEpsilon = Vector::kEpsilon * 10;

Catch::Approx approx(double value) {
    return Catch::Approx(value).margin(kTolerance);
}

Vector makeVector(double startX, double startY, double startZ, double endX, double endY, double endZ) {
    return Vector(Point3D{startX, startY, startZ}, Point3D{endX, endY, endZ});
}

Vector fromOrigin(double x, double y, double z) {
    return makeVector(0, 0, 0, x, y, z);
}

void requirePoint(const Point3D& point, double x, double y, double z) {
    REQUIRE(point.x == approx(x));
    REQUIRE(point.y == approx(y));
    REQUIRE(point.z == approx(z));
}

std::string writeToString(const Vector& vector) {
    std::ostringstream output;
    output << vector;
    return output.str();
}

void requireReadFails(const char* text) {
    std::istringstream input(text);
    Vector target = fromOrigin(7, 7, 7);
    input >> target;
    REQUIRE(input.fail());
    REQUIRE(target == fromOrigin(7, 7, 7));
}

}  // namespace

// ---------------------------------------------------------------- construction and accessors

TEST_CASE("Vector(): default is zero vector at origin", "[Vector]") {
    const Vector vector;
    requirePoint(vector.getStart(), 0, 0, 0);
    requirePoint(vector.getEnd(), 0, 0, 0);
}

TEST_CASE("Vector::getStart: returns start as given", "[Vector]") {
    const Vector vector = makeVector(1, 2, 3, 4, 6, 8);
    requirePoint(vector.getStart(), 1, 2, 3);
}

TEST_CASE("Vector::getEnd: returns end as given", "[Vector]") {
    const Vector vector = makeVector(1, 2, 3, 4, 6, 8);
    requirePoint(vector.getEnd(), 4, 6, 8);
}

TEST_CASE("Vector::displacement: end minus start", "[Vector]") {
    const Vector vector = makeVector(1, 2, 3, 4, 6, 8);
    requirePoint(vector.displacement(), 3, 4, 5);
}

TEST_CASE("Vector::displacement: negative components", "[Vector]") {
    const Vector vector = makeVector(5, 5, 5, 2, 7, 1);
    requirePoint(vector.displacement(), -3, 2, -4);
}

// ---------------------------------------------------------------- copying

TEST_CASE("Vector: copy constructor creates equal vector", "[Vector]") {
    const Vector original = makeVector(1, 2, 3, 4, 5, 6);
    const Vector copy(original);
    REQUIRE(copy == original);
}

TEST_CASE("Vector: copy assignment creates equal vector", "[Vector]") {
    const Vector original = makeVector(1, 2, 3, 4, 5, 6);
    Vector assigned;
    assigned = original;
    REQUIRE(assigned == original);
}

TEST_CASE("Vector: modifying copy does not change original", "[Vector]") {
    const Vector original = makeVector(1, 2, 3, 4, 5, 6);
    Vector copy(original);
    copy += fromOrigin(1, 1, 1);
    REQUIRE(copy != original);
    requirePoint(original.getEnd(), 4, 5, 6);
}

// ---------------------------------------------------------------- length

TEST_CASE("Vector::length: zero vector is 0", "[Vector]") {
    const Vector vector;
    REQUIRE(vector.length() == approx(0));
}

TEST_CASE("Vector::length: 3-4-5 triangle", "[Vector]") {
    const Vector vector = fromOrigin(3, 4, 0);
    REQUIRE(vector.length() == approx(5));
}

TEST_CASE("Vector::length: start point does not matter", "[Vector]") {
    const Vector vector = makeVector(1, 1, 1, 3, 3, 2);
    REQUIRE(vector.length() == approx(3));
}

TEST_CASE("Vector::length: negative components", "[Vector]") {
    const Vector vector = fromOrigin(-2, -3, -6);
    REQUIRE(vector.length() == approx(7));
}

// ---------------------------------------------------------------- addition

TEST_CASE("Vector::operator+=: adds components", "[Vector]") {
    Vector accumulator = makeVector(1, 1, 1, 2, 3, 4);
    accumulator += fromOrigin(4, 5, 6);
    requirePoint(accumulator.getEnd(), 6, 8, 10);
}

TEST_CASE("Vector::operator+=: start of left operand is kept", "[Vector]") {
    Vector accumulator = makeVector(1, 1, 1, 2, 3, 4);
    accumulator += makeVector(9, 9, 9, 13, 14, 15);
    requirePoint(accumulator.getStart(), 1, 1, 1);
}

TEST_CASE("Vector::operator+: result matches compound form", "[Vector]") {
    const Vector first = makeVector(1, 1, 1, 2, 3, 4);
    const Vector second = fromOrigin(4, 5, 6);
    Vector accumulator = first;
    accumulator += second;
    const Vector sum = first + second;
    REQUIRE(sum == accumulator);
}

TEST_CASE("Vector::operator+: operands stay unchanged", "[Vector]") {
    const Vector first = fromOrigin(1, 2, 3);
    const Vector second = fromOrigin(4, 5, 6);
    const Vector sum = first + second;
    requirePoint(sum.getEnd(), 5, 7, 9);
    requirePoint(first.getEnd(), 1, 2, 3);
    requirePoint(second.getEnd(), 4, 5, 6);
}

// ---------------------------------------------------------------- subtraction

TEST_CASE("Vector::operator-=: subtracts components", "[Vector]") {
    Vector accumulator = fromOrigin(5, 7, 9);
    accumulator -= fromOrigin(1, 2, 3);
    requirePoint(accumulator.getEnd(), 4, 5, 6);
}

TEST_CASE("Vector::operator-: result matches compound form", "[Vector]") {
    const Vector first = fromOrigin(5, 7, 9);
    const Vector second = fromOrigin(1, 2, 3);
    Vector accumulator = first;
    accumulator -= second;
    const Vector difference = first - second;
    REQUIRE(difference == accumulator);
}

TEST_CASE("Vector::operator-: subtracting itself gives zero length", "[Vector]") {
    const Vector vector = makeVector(1, 2, 3, 4, 5, 6);
    const Vector difference = vector - vector;
    REQUIRE(difference.length() == approx(0));
    requirePoint(difference.getStart(), 1, 2, 3);
}

// ---------------------------------------------------------------- cross product

TEST_CASE("Vector::operator*: x cross y is z", "[Vector]") {
    const Vector product = fromOrigin(1, 0, 0) * fromOrigin(0, 1, 0);
    requirePoint(product.getEnd(), 0, 0, 1);
}

TEST_CASE("Vector::operator*: y cross x is minus z", "[Vector]") {
    const Vector product = fromOrigin(0, 1, 0) * fromOrigin(1, 0, 0);
    requirePoint(product.getEnd(), 0, 0, -1);
}

TEST_CASE("Vector::operator*: parallel vectors give zero", "[Vector]") {
    const Vector product = fromOrigin(1, 2, 3) * fromOrigin(2, 4, 6);
    REQUIRE(product.length() == approx(0));
}

TEST_CASE("Vector::operator*: general vectors", "[Vector]") {
    const Vector product = fromOrigin(1, 2, 3) * fromOrigin(4, 5, 6);
    requirePoint(product.getEnd(), -3, 6, -3);
}

TEST_CASE("Vector::operator*=: start of left operand is kept", "[Vector]") {
    Vector accumulator = makeVector(1, 1, 1, 2, 1, 1);
    accumulator *= fromOrigin(0, 1, 0);
    requirePoint(accumulator.getStart(), 1, 1, 1);
    requirePoint(accumulator.getEnd(), 1, 1, 2);
}

TEST_CASE("Vector::operator*: result matches compound form", "[Vector]") {
    const Vector first = fromOrigin(1, 2, 3);
    const Vector second = fromOrigin(4, 5, 6);
    Vector accumulator = first;
    accumulator *= second;
    const Vector product = first * second;
    REQUIRE(product == accumulator);
}

// ---------------------------------------------------------------- multiplication by number

TEST_CASE("Vector::operator*: vector times number", "[Vector]") {
    const Vector vector = makeVector(1, 1, 1, 2, 3, 4);
    const Vector scaled = vector * 2.0;
    requirePoint(scaled.getEnd(), 3, 5, 7);
}

TEST_CASE("Vector::operator*: number times vector", "[Vector]") {
    const Vector vector = makeVector(1, 1, 1, 2, 3, 4);
    const Vector scaled = 2.0 * vector;
    requirePoint(scaled.getEnd(), 3, 5, 7);
}

TEST_CASE("Vector::operator*=: negative factor reverses direction", "[Vector]") {
    Vector accumulator = makeVector(1, 1, 1, 2, 3, 4);
    accumulator *= -1.0;
    requirePoint(accumulator.getEnd(), 0, -1, -2);
}

TEST_CASE("Vector::operator*=: zero factor collapses vector to its start", "[Vector]") {
    Vector accumulator = makeVector(1, 1, 1, 2, 3, 4);
    accumulator *= 0.0;
    requirePoint(accumulator.getEnd(), 1, 1, 1);
}

TEST_CASE("Vector::operator*=: start is kept", "[Vector]") {
    Vector accumulator = makeVector(1, 2, 3, 4, 5, 6);
    accumulator *= 3.0;
    requirePoint(accumulator.getStart(), 1, 2, 3);
}

// ---------------------------------------------------------------- division by number

TEST_CASE("Vector::operator/: divides components", "[Vector]") {
    const Vector quotient = fromOrigin(2, 4, 6) / 2.0;
    requirePoint(quotient.getEnd(), 1, 2, 3);
}

TEST_CASE("Vector::operator/=: divides components", "[Vector]") {
    Vector accumulator = fromOrigin(2, 4, 6);
    accumulator /= 4.0;
    requirePoint(accumulator.getEnd(), 0.5, 1, 1.5);
}

TEST_CASE("Vector::operator/: negative divisor reverses direction", "[Vector]") {
    const Vector quotient = fromOrigin(2, 4, 6) / -2.0;
    requirePoint(quotient.getEnd(), -1, -2, -3);
}

TEST_CASE("Vector::operator/: zero divisor throws invalid_argument", "[Vector]") {
    const Vector vector = fromOrigin(2, 4, 6);
    REQUIRE_THROWS_AS(vector / 0.0, std::invalid_argument);
}

TEST_CASE("Vector::operator/=: zero divisor throws invalid_argument", "[Vector]") {
    Vector accumulator = fromOrigin(2, 4, 6);
    REQUIRE_THROWS_AS(accumulator /= 0.0, std::invalid_argument);
}

TEST_CASE("Vector::operator/=: negative zero divisor throws invalid_argument", "[Vector]") {
    Vector accumulator = fromOrigin(2, 4, 6);
    REQUIRE_THROWS_AS(accumulator /= -0.0, std::invalid_argument);
}

TEST_CASE("Vector::operator/=: divisor not above epsilon throws invalid_argument", "[Vector]") {
    Vector accumulator = fromOrigin(2, 4, 6);
    REQUIRE_THROWS_AS(accumulator /= Vector::kEpsilon, std::invalid_argument);
}

TEST_CASE("Vector::operator/=: failed division leaves vector unchanged", "[Vector]") {
    Vector accumulator = fromOrigin(2, 4, 6);
    REQUIRE_THROWS_AS(accumulator /= 0.0, std::invalid_argument);
    requirePoint(accumulator.getEnd(), 2, 4, 6);
}

// ---------------------------------------------------------------- cosine

TEST_CASE("Vector::cosineBetween: perpendicular vectors give 0", "[Vector]") {
    const double cosine = fromOrigin(1, 0, 0).cosineBetween(fromOrigin(0, 1, 0));
    REQUIRE(cosine == approx(0));
}

TEST_CASE("Vector::cosineBetween: codirectional vectors give 1", "[Vector]") {
    const double cosine = fromOrigin(1, 0, 0).cosineBetween(fromOrigin(5, 0, 0));
    REQUIRE(cosine == approx(1));
}

TEST_CASE("Vector::cosineBetween: opposite vectors give -1", "[Vector]") {
    const double cosine = fromOrigin(1, 0, 0).cosineBetween(fromOrigin(-2, 0, 0));
    REQUIRE(cosine == approx(-1));
}

TEST_CASE("Vector::cosineBetween: 45 degrees", "[Vector]") {
    const double cosine = fromOrigin(1, 0, 0).cosineBetween(fromOrigin(1, 1, 0));
    REQUIRE(cosine == approx(kSqrtOfHalf));
}

TEST_CASE("Vector::cosineBetween: start points do not matter", "[Vector]") {
    const Vector first = makeVector(5, 5, 5, 6, 5, 5);
    const Vector second = makeVector(-1, -1, -1, -1, 0, -1);
    REQUIRE(first.cosineBetween(second) == approx(0));
}

TEST_CASE("Vector::cosineBetween: result of identical vectors never exceeds 1", "[Vector]") {
    const Vector vector = fromOrigin(0.1, 0.2, 0.3);
    const double cosine = vector.cosineBetween(vector);
    REQUIRE(cosine <= 1.0);
}

TEST_CASE("Vector::cosineBetween: result of opposite vectors never below -1", "[Vector]") {
    const Vector vector = fromOrigin(0.1, 0.2, 0.3);
    const Vector opposite = fromOrigin(-0.1, -0.2, -0.3);
    const double cosine = vector.cosineBetween(opposite);
    REQUIRE(cosine >= -1.0);
}

TEST_CASE("Vector::cosineBetween: zero other vector throws domain_error", "[Vector]") {
    const Vector vector = fromOrigin(1, 0, 0);
    REQUIRE_THROWS_AS(vector.cosineBetween(Vector()), std::domain_error);
}

TEST_CASE("Vector::cosineBetween: zero own vector throws domain_error", "[Vector]") {
    const Vector vector = fromOrigin(1, 0, 0);
    REQUIRE_THROWS_AS(Vector().cosineBetween(vector), std::domain_error);
}

TEST_CASE("Vector::cosineBetween: vector shorter than epsilon counts as zero", "[Vector]") {
    const Vector tiny = fromOrigin(kWithinEpsilon, 0, 0);
    const Vector vector = fromOrigin(1, 0, 0);
    REQUIRE_THROWS_AS(vector.cosineBetween(tiny), std::domain_error);
}

// ---------------------------------------------------------------- equality

TEST_CASE("Vector::operator==: same ends", "[Vector]") {
    const Vector first = makeVector(1, 2, 3, 4, 5, 6);
    const Vector second = makeVector(1, 2, 3, 4, 5, 6);
    REQUIRE(first == second);
    REQUIRE_FALSE(first != second);
}

TEST_CASE("Vector::operator==: different start x", "[Vector]") {
    REQUIRE(makeVector(1, 2, 3, 4, 5, 6) != makeVector(0, 2, 3, 4, 5, 6));
}

TEST_CASE("Vector::operator==: different start y", "[Vector]") {
    REQUIRE(makeVector(1, 2, 3, 4, 5, 6) != makeVector(1, 0, 3, 4, 5, 6));
}

TEST_CASE("Vector::operator==: different start z", "[Vector]") {
    REQUIRE(makeVector(1, 2, 3, 4, 5, 6) != makeVector(1, 2, 0, 4, 5, 6));
}

TEST_CASE("Vector::operator==: different end x", "[Vector]") {
    REQUIRE(makeVector(1, 2, 3, 4, 5, 6) != makeVector(1, 2, 3, 0, 5, 6));
}

TEST_CASE("Vector::operator==: different end y", "[Vector]") {
    REQUIRE(makeVector(1, 2, 3, 4, 5, 6) != makeVector(1, 2, 3, 4, 0, 6));
}

TEST_CASE("Vector::operator==: different end z", "[Vector]") {
    REQUIRE(makeVector(1, 2, 3, 4, 5, 6) != makeVector(1, 2, 3, 4, 5, 7));
}

TEST_CASE("Vector::operator==: same displacement from different starts", "[Vector]") {
    REQUIRE(fromOrigin(1, 0, 0) != makeVector(1, 1, 1, 2, 1, 1));
}

TEST_CASE("Vector::operator==: same length but different direction", "[Vector]") {
    REQUIRE(fromOrigin(3, 4, 0) != fromOrigin(0, 5, 0));
}

TEST_CASE("Vector::operator==: difference below epsilon is ignored", "[Vector]") {
    const Vector exact = makeVector(1, 2, 3, 4, 5, 6);
    const Vector shifted = makeVector(1, 2, 3, 4 + kWithinEpsilon, 5, 6);
    REQUIRE(exact == shifted);
}

TEST_CASE("Vector::operator==: difference above epsilon is noticed", "[Vector]") {
    const Vector exact = makeVector(1, 2, 3, 4, 5, 6);
    const Vector shifted = makeVector(1, 2, 3, 4 + kBeyondEpsilon, 5, 6);
    REQUIRE(exact != shifted);
}

// ---------------------------------------------------------------- comparison by length

TEST_CASE("Vector::operator<: shorter is less", "[Vector]") {
    const Vector shorter = fromOrigin(3, 4, 0);
    const Vector longer = fromOrigin(6, 8, 0);
    REQUIRE(shorter < longer);
    REQUIRE_FALSE(longer < shorter);
}

TEST_CASE("Vector::operator>: longer is greater", "[Vector]") {
    const Vector shorter = fromOrigin(3, 4, 0);
    const Vector longer = fromOrigin(6, 8, 0);
    REQUIRE(longer > shorter);
    REQUIRE_FALSE(shorter > longer);
}

TEST_CASE("Vector::operator<=: shorter and equal length", "[Vector]") {
    const Vector shorter = fromOrigin(3, 4, 0);
    const Vector longer = fromOrigin(6, 8, 0);
    const Vector sameLength = fromOrigin(0, 5, 0);
    REQUIRE(shorter <= longer);
    REQUIRE(shorter <= sameLength);
    REQUIRE_FALSE(longer <= shorter);
}

TEST_CASE("Vector::operator>=: longer and equal length", "[Vector]") {
    const Vector shorter = fromOrigin(3, 4, 0);
    const Vector longer = fromOrigin(6, 8, 0);
    const Vector sameLength = fromOrigin(0, 5, 0);
    REQUIRE(longer >= shorter);
    REQUIRE(shorter >= sameLength);
    REQUIRE_FALSE(shorter >= longer);
}

TEST_CASE("Vector: equal lengths are neither less nor greater", "[Vector]") {
    const Vector first = fromOrigin(3, 4, 0);
    const Vector second = fromOrigin(0, 5, 0);
    REQUIRE_FALSE(first < second);
    REQUIRE_FALSE(first > second);
}

TEST_CASE("Vector: length difference below epsilon counts as equal", "[Vector]") {
    const Vector first = fromOrigin(5, 0, 0);
    const Vector second = fromOrigin(5 + kWithinEpsilon, 0, 0);
    REQUIRE_FALSE(first < second);
    REQUIRE_FALSE(second > first);
    REQUIRE(first <= second);
    REQUIRE(second >= first);
}

TEST_CASE("Vector: length difference above epsilon is ordered", "[Vector]") {
    const Vector first = fromOrigin(5, 0, 0);
    const Vector second = fromOrigin(5 + kBeyondEpsilon, 0, 0);
    REQUIRE(first < second);
    REQUIRE(second > first);
}

// ---------------------------------------------------------------- output

TEST_CASE("operator<<: integer coordinates", "[Vector]") {
    REQUIRE(writeToString(makeVector(1, 2, 3, 4, 5, 6)) == "(1, 2, 3) -> (4, 5, 6)");
}

TEST_CASE("operator<<: negative and fractional coordinates", "[Vector]") {
    REQUIRE(writeToString(makeVector(-1.5, 0, 2, 3, 4, -5.25)) == "(-1.5, 0, 2) -> (3, 4, -5.25)");
}

TEST_CASE("operator<<: default vector", "[Vector]") {
    REQUIRE(writeToString(Vector()) == "(0, 0, 0) -> (0, 0, 0)");
}

// ---------------------------------------------------------------- input

TEST_CASE("operator>>: valid vector", "[Vector]") {
    std::istringstream input("(-1.5, 0, 2) -> (3, 4, -5.25)");
    Vector target;
    input >> target;
    REQUIRE_FALSE(input.fail());
    REQUIRE(target == makeVector(-1.5, 0, 2, 3, 4, -5.25));
}

TEST_CASE("operator>>: whitespace is optional", "[Vector]") {
    std::istringstream input("(1,2,3)->(4,5,6)");
    Vector target;
    input >> target;
    REQUIRE(target == makeVector(1, 2, 3, 4, 5, 6));
}

TEST_CASE("operator>>: output and input are mutually inverse", "[Vector]") {
    const Vector original = makeVector(1, 2, 3, 4, 5, 6);
    std::istringstream input(writeToString(original));
    Vector restored;
    input >> restored;
    REQUIRE(restored == original);
}

TEST_CASE("operator>>: two vectors from one stream", "[Vector]") {
    std::istringstream input("(0, 0, 0) -> (1, 1, 1) (2, 2, 2) -> (3, 3, 3)");
    Vector first;
    Vector second;
    input >> first;
    input >> second;
    REQUIRE(first == makeVector(0, 0, 0, 1, 1, 1));
    REQUIRE(second == makeVector(2, 2, 2, 3, 3, 3));
}

TEST_CASE("operator>>: empty stream fails and keeps vector", "[Vector]") {
    requireReadFails("");
}

TEST_CASE("operator>>: square brackets fail and keep vector", "[Vector]") {
    requireReadFails("[1, 2, 3] -> (4, 5, 6)");
}

TEST_CASE("operator>>: wrong arrow fails and keeps vector", "[Vector]") {
    requireReadFails("(1, 2, 3) => (4, 5, 6)");
}

TEST_CASE("operator>>: missing arrow fails and keeps vector", "[Vector]") {
    requireReadFails("(1, 2, 3) (4, 5, 6)");
}

TEST_CASE("operator>>: non-numeric start coordinate fails and keeps vector", "[Vector]") {
    requireReadFails("(a, 2, 3) -> (4, 5, 6)");
}

TEST_CASE("operator>>: non-numeric end coordinate fails and keeps vector", "[Vector]") {
    requireReadFails("(1, 2, 3) -> (4, x, 6)");
}

TEST_CASE("operator>>: missing comma fails and keeps vector", "[Vector]") {
    requireReadFails("(1 2, 3) -> (4, 5, 6)");
}

TEST_CASE("operator>>: missing coordinate fails and keeps vector", "[Vector]") {
    requireReadFails("(1, 2) -> (4, 5, 6)");
}

TEST_CASE("operator>>: unclosed end point fails and keeps vector", "[Vector]") {
    requireReadFails("(1, 2, 3) -> (4, 5");
}

TEST_CASE("operator>>: unclosed start point fails and keeps vector", "[Vector]") {
    requireReadFails("(1, 2, 3 -> (4, 5, 6)");
}