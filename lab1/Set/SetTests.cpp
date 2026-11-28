#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

#include <cstddef>
#include <sstream>
#include <stdexcept>
#include <string>

#include "Set.h"

namespace {

constexpr std::size_t kPowerSetOfThreeCardinality = 8;
constexpr std::size_t kPowerSetOfTwoCardinality = 4;
constexpr std::size_t kTaskExampleCardinality = 6;

Set parse(const char* text) {
    return Set::fromString(text);
}

Set makeNumberedSet(std::size_t count) {
    Set result;
    for (std::size_t index = 0; index < count; ++index) {
        result.add(Element(std::to_string(index)));
    }
    return result;
}

std::string writeToString(const Set& set) {
    std::ostringstream output;
    output << set;
    return output.str();
}

void requireParseFails(const char* text) {
    REQUIRE_THROWS_AS(Set::fromString(text), std::invalid_argument);
}

void requireReadFails(const char* text) {
    std::istringstream input(text);
    Set target = parse("{keep}");
    input >> target;
    REQUIRE(input.fail());
    REQUIRE(target == parse("{keep}"));
}

}  // namespace

// ---------------------------------------------------------------- Element: construction

TEST_CASE("Element(string): creates atom", "[Element]") {
    const Element atom(std::string("a"));
    REQUIRE_FALSE(atom.isSet());
    REQUIRE(atom.getAtom() == "a");
}

TEST_CASE("Element(const char*): creates atom", "[Element]") {
    const Element atom("abc");
    REQUIRE_FALSE(atom.isSet());
    REQUIRE(atom.getAtom() == "abc");
}

TEST_CASE("Element(string): atom with inner space is allowed", "[Element]") {
    const Element atom("a b");
    REQUIRE(atom.getAtom() == "a b");
}

TEST_CASE("Element(string): empty name throws", "[Element]") {
    REQUIRE_THROWS_AS(Element(""), std::invalid_argument);
}

TEST_CASE("Element(string): leading space throws", "[Element]") {
    REQUIRE_THROWS_AS(Element(" a"), std::invalid_argument);
}

TEST_CASE("Element(string): trailing space throws", "[Element]") {
    REQUIRE_THROWS_AS(Element("a "), std::invalid_argument);
}

TEST_CASE("Element(string): comma inside throws", "[Element]") {
    REQUIRE_THROWS_AS(Element("a,b"), std::invalid_argument);
}

TEST_CASE("Element(string): braces inside throw", "[Element]") {
    REQUIRE_THROWS_AS(Element("{a}"), std::invalid_argument);
    REQUIRE_THROWS_AS(Element("a}"), std::invalid_argument);
}

TEST_CASE("Element(const char*): nullptr throws", "[Element]") {
    const char* missingName = nullptr;
    REQUIRE_THROWS_AS(Element(missingName), std::invalid_argument);
}

TEST_CASE("Element(Set): creates set element", "[Element]") {
    const Element nested(parse("{a, b}"));
    REQUIRE(nested.isSet());
    REQUIRE(nested.getSet() == parse("{b, a}"));
}

TEST_CASE("Element(Set): later changes of source do not affect element", "[Element]") {
    Set source = parse("{a}");
    const Element nested(source);
    source.add("z");
    REQUIRE(nested.getSet() == parse("{a}"));
}

TEST_CASE("Element: copy keeps value", "[Element]") {
    const Element original(parse("{a, {b}}"));
    const Element copy(original);
    Element assigned("x");
    assigned = original;
    REQUIRE(copy == original);
    REQUIRE(assigned == original);
}

// ---------------------------------------------------------------- Element: accessors

TEST_CASE("Element::getAtom: set element throws logic_error", "[Element]") {
    const Element nested(parse("{a}"));
    REQUIRE_THROWS_AS(nested.getAtom(), std::logic_error);
}

TEST_CASE("Element::getSet: atom element throws logic_error", "[Element]") {
    const Element atom("a");
    REQUIRE_THROWS_AS(atom.getSet(), std::logic_error);
}

TEST_CASE("Element::toString: atom", "[Element]") {
    const Element atom("abc");
    REQUIRE(atom.toString() == "abc");
}

TEST_CASE("Element::toString: set", "[Element]") {
    const Element nested(parse("{a, {b}}"));
    REQUIRE(nested.toString() == "{a, {b}}");
}

// ---------------------------------------------------------------- Element: equality

TEST_CASE("Element::operator==: same atoms", "[Element]") {
    REQUIRE(Element("a") == Element("a"));
    REQUIRE_FALSE(Element("a") != Element("a"));
}

TEST_CASE("Element::operator==: different atoms", "[Element]") {
    REQUIRE(Element("a") != Element("b"));
    REQUIRE_FALSE(Element("a") == Element("b"));
}

TEST_CASE("Element::operator==: sets with different order are equal", "[Element]") {
    const Element left(parse("{a, b}"));
    const Element right(parse("{b, a}"));
    REQUIRE(left == right);
}

TEST_CASE("Element::operator==: different sets", "[Element]") {
    const Element left(parse("{a}"));
    const Element right(parse("{b}"));
    REQUIRE(left != right);
}

TEST_CASE("Element::operator==: atom differs from set with same name", "[Element]") {
    const Element atom("a");
    const Element nested(parse("{a}"));
    REQUIRE(atom != nested);
    REQUIRE(nested != atom);
}

// ---------------------------------------------------------------- Element::fromString

TEST_CASE("Element::fromString: atom is trimmed", "[Element]") {
    const Element atom = Element::fromString("  a ");
    REQUIRE(atom == Element("a"));
}

TEST_CASE("Element::fromString: set is parsed", "[Element]") {
    const Element nested = Element::fromString(" {a, {b}} ");
    REQUIRE(nested == Element(parse("{a, {b}}")));
}

TEST_CASE("Element::fromString: blank text throws", "[Element]") {
    REQUIRE_THROWS_AS(Element::fromString("   "), std::invalid_argument);
}

TEST_CASE("Element::fromString: unclosed set throws", "[Element]") {
    REQUIRE_THROWS_AS(Element::fromString("{a"), std::invalid_argument);
}

// ---------------------------------------------------------------- Set: isEmpty / cardinality

TEST_CASE("Set::isEmpty: new set is empty", "[Set]") {
    const Set set;
    REQUIRE(set.isEmpty());
}

TEST_CASE("Set::isEmpty: set with atom is not empty", "[Set]") {
    Set set;
    set.add("a");
    REQUIRE_FALSE(set.isEmpty());
}

TEST_CASE("Set::isEmpty: set with empty subset is not empty", "[Set]") {
    Set set;
    set.add(Set());
    REQUIRE_FALSE(set.isEmpty());
}

TEST_CASE("Set::cardinality: empty set is 0", "[Set]") {
    const Set set;
    REQUIRE(set.cardinality() == 0);
}

TEST_CASE("Set::cardinality: grows with each new atom", "[Set]") {
    Set set;
    set.add("a");
    REQUIRE(set.cardinality() == 1);
    set.add("b");
    REQUIRE(set.cardinality() == 2);
}

TEST_CASE("Set::cardinality: counts nested set as one element", "[Set]") {
    const Set set = parse("{a, {b, c}}");
    REQUIRE(set.cardinality() == 2);
}

// ---------------------------------------------------------------- Set::add

TEST_CASE("Set::add: new atom returns true", "[Set]") {
    Set set;
    REQUIRE(set.add("a"));
    REQUIRE(set["a"]);
}

TEST_CASE("Set::add: duplicate atom returns false", "[Set]") {
    Set set;
    set.add("a");
    REQUIRE_FALSE(set.add("a"));
    REQUIRE(set.cardinality() == 1);
}

TEST_CASE("Set::add: multi-character atoms", "[Set]") {
    Set set;
    REQUIRE(set.add("abc"));
    REQUIRE(set.add("123"));
    REQUIRE(set.add("a1b2"));
}

TEST_CASE("Set::add: new subset returns true", "[Set]") {
    Set set;
    const Set subset = parse("{a}");
    REQUIRE(set.add(subset));
    REQUIRE(set[subset]);
}

TEST_CASE("Set::add: duplicate subset with other order returns false", "[Set]") {
    Set set = parse("{{a, b}}");
    const Set reordered = parse("{b, a}");
    REQUIRE_FALSE(set.add(reordered));
    REQUIRE(set.cardinality() == 1);
}

TEST_CASE("Set::add: empty subset can be added only once", "[Set]") {
    Set set;
    REQUIRE(set.add(Set()));
    REQUIRE_FALSE(set.add(Set()));
}

TEST_CASE("Set::add: different subsets are all kept", "[Set]") {
    Set set;
    REQUIRE(set.add(parse("{a}")));
    REQUIRE(set.add(parse("{b}")));
    REQUIRE(set.cardinality() == 2);
}

// ---------------------------------------------------------------- Set::remove

TEST_CASE("Set::remove: existing atom is removed", "[Set]") {
    Set set = parse("{a, b}");
    REQUIRE(set.remove("a"));
    REQUIRE_FALSE(set["a"]);
    REQUIRE(set["b"]);
}

TEST_CASE("Set::remove: missing atom returns false", "[Set]") {
    Set set = parse("{a}");
    REQUIRE_FALSE(set.remove("z"));
    REQUIRE(set.cardinality() == 1);
}

TEST_CASE("Set::remove: repeated removal returns false", "[Set]") {
    Set set = parse("{a}");
    REQUIRE(set.remove("a"));
    REQUIRE_FALSE(set.remove("a"));
}

TEST_CASE("Set::remove: existing subset is removed", "[Set]") {
    Set set = parse("{{a}}");
    REQUIRE(set.remove(parse("{a}")));
    REQUIRE(set.isEmpty());
}

TEST_CASE("Set::remove: missing subset returns false", "[Set]") {
    Set set = parse("{{a}}");
    REQUIRE_FALSE(set.remove(parse("{b}")));
    REQUIRE(set.cardinality() == 1);
}

TEST_CASE("Set::remove: empty subset", "[Set]") {
    Set set = parse("{{}}");
    REQUIRE(set.remove(Set()));
    REQUIRE_FALSE(set.remove(Set()));
}

// ---------------------------------------------------------------- Set::contains / operator[]

TEST_CASE("Set::contains: present atom", "[Set]") {
    const Set set = parse("{a, b}");
    REQUIRE(set.contains("a"));
    REQUIRE(set.contains("b"));
}

TEST_CASE("Set::contains: absent atom", "[Set]") {
    const Set set = parse("{a}");
    REQUIRE_FALSE(set.contains("z"));
}

TEST_CASE("Set::contains: atom inside nested set is not a member", "[Set]") {
    const Set set = parse("{{a}}");
    REQUIRE_FALSE(set.contains("a"));
}

TEST_CASE("Set::operator[]: present atom", "[Set]") {
    const Set set = parse("{a, b}");
    REQUIRE(set["a"]);
    REQUIRE(set["b"]);
}

TEST_CASE("Set::operator[]: absent atom", "[Set]") {
    const Set set = parse("{a}");
    REQUIRE_FALSE(set["z"]);
}

TEST_CASE("Set::operator[]: present subset regardless of element order", "[Set]") {
    const Set set = parse("{a, {b, c}}");
    const Set reordered = parse("{c, b}");
    REQUIRE(set[reordered]);
}

TEST_CASE("Set::operator[]: absent subset", "[Set]") {
    const Set set = parse("{{x}}");
    const Set other = parse("{y}");
    REQUIRE_FALSE(set[other]);
}

TEST_CASE("Set::operator[]: empty subset", "[Set]") {
    const Set withEmpty = parse("{{}}");
    const Set withoutEmpty = parse("{a}");
    REQUIRE(withEmpty[Set()]);
    REQUIRE_FALSE(withoutEmpty[Set()]);
}

// ---------------------------------------------------------------- Set::operator== / !=

TEST_CASE("Set::operator==: both empty", "[Set]") {
    const Set first;
    const Set second;
    REQUIRE(first == second);
    REQUIRE_FALSE(first != second);
}

TEST_CASE("Set::operator==: same atoms in different order", "[Set]") {
    REQUIRE(parse("{a, b, c}") == parse("{c, a, b}"));
}

TEST_CASE("Set::operator==: different atoms", "[Set]") {
    REQUIRE(parse("{x}") != parse("{y}"));
    REQUIRE_FALSE(parse("{x}") == parse("{y}"));
}

TEST_CASE("Set::operator==: different cardinality", "[Set]") {
    REQUIRE(parse("{x, y}") != parse("{x}"));
    REQUIRE(parse("{x}") != parse("{x, y}"));
}

TEST_CASE("Set::operator==: same nested sets", "[Set]") {
    REQUIRE(parse("{a, {b, c}}") == parse("{{c, b}, a}"));
}

TEST_CASE("Set::operator==: different nested sets", "[Set]") {
    REQUIRE(parse("{a, {b, c}}") != parse("{a, {b}}"));
}

TEST_CASE("Set::operator==: same size but different member", "[Set]") {
    REQUIRE(parse("{a, {b}}") != parse("{a, x}"));
}

// ---------------------------------------------------------------- Set: copy

TEST_CASE("Set: copy constructor creates equal set", "[Set]") {
    const Set original = parse("{a, {b, c}}");
    const Set copy(original);
    REQUIRE(copy == original);
}

TEST_CASE("Set: copy assignment creates equal set", "[Set]") {
    const Set original = parse("{a, {b, c}}");
    Set assigned;
    assigned = original;
    REQUIRE(assigned == original);
}

TEST_CASE("Set: modifying copy does not change original", "[Set]") {
    const Set original = parse("{a}");
    Set copy(original);
    copy.add("z");
    REQUIRE(copy != original);
    REQUIRE(original.cardinality() == 1);
}

// ---------------------------------------------------------------- Set: union

TEST_CASE("Set::operator+=: union of disjoint sets", "[Set]") {
    Set accumulator = parse("{x}");
    accumulator += parse("{y}");
    REQUIRE(accumulator == parse("{x, y}"));
}

TEST_CASE("Set::operator+=: duplicates collapse", "[Set]") {
    Set accumulator = parse("{x}");
    accumulator += parse("{x, y}");
    REQUIRE(accumulator.cardinality() == 2);
}

TEST_CASE("Set::operator+=: self-application does not change set", "[Set]") {
    Set accumulator = parse("{z, {q}}");
    accumulator += accumulator;
    REQUIRE(accumulator == parse("{z, {q}}"));
}

TEST_CASE("Set::operator+=: equal subsets collapse", "[Set]") {
    Set accumulator = parse("{{a}}");
    accumulator += parse("{{a}}");
    REQUIRE(accumulator.cardinality() == 1);
}

TEST_CASE("Set::operator+=: different subsets are both kept", "[Set]") {
    Set accumulator = parse("{{a}}");
    accumulator += parse("{{b}}");
    REQUIRE(accumulator.cardinality() == 2);
}

TEST_CASE("Set::operator+: result contains both operands", "[Set]") {
    const Set first = parse("{a, b, {c}}");
    const Set second = parse("{b, d, {c}}");
    const Set result = first + second;
    REQUIRE(result == parse("{a, b, d, {c}}"));
}

TEST_CASE("Set::operator+: operands stay unchanged", "[Set]") {
    const Set first = parse("{x}");
    const Set second = parse("{y}");
    const Set result = first + second;
    REQUIRE(result.cardinality() == 2);
    REQUIRE(first == parse("{x}"));
    REQUIRE(second == parse("{y}"));
}

TEST_CASE("Set::operator+: union of empty sets is empty", "[Set]") {
    const Set result = Set() + Set();
    REQUIRE(result.isEmpty());
}

// ---------------------------------------------------------------- Set: intersection

TEST_CASE("Set::operator*=: keeps only common elements", "[Set]") {
    Set accumulator = parse("{x, y}");
    accumulator *= parse("{y, z}");
    REQUIRE(accumulator == parse("{y}"));
}

TEST_CASE("Set::operator*=: self-application does not change set", "[Set]") {
    Set accumulator = parse("{q, {r}}");
    accumulator *= accumulator;
    REQUIRE(accumulator == parse("{q, {r}}"));
}

TEST_CASE("Set::operator*=: no common atoms gives empty set", "[Set]") {
    Set accumulator = parse("{a}");
    accumulator *= parse("{b}");
    REQUIRE(accumulator.isEmpty());
}

TEST_CASE("Set::operator*=: common subset is kept", "[Set]") {
    Set accumulator = parse("{{a}, x}");
    accumulator *= parse("{{a}, y}");
    REQUIRE(accumulator == parse("{{a}}"));
}

TEST_CASE("Set::operator*=: no common subsets gives empty set", "[Set]") {
    Set accumulator = parse("{{a}}");
    accumulator *= parse("{{b}}");
    REQUIRE(accumulator.isEmpty());
}

TEST_CASE("Set::operator*: intersection with empty set is empty", "[Set]") {
    const Set result = parse("{a, b}") * Set();
    REQUIRE(result.isEmpty());
}

TEST_CASE("Set::operator*: operands stay unchanged", "[Set]") {
    const Set first = parse("{x, y}");
    const Set second = parse("{y}");
    const Set result = first * second;
    REQUIRE(result == parse("{y}"));
    REQUIRE(first.cardinality() == 2);
    REQUIRE(second.cardinality() == 1);
}

// ---------------------------------------------------------------- Set: difference

TEST_CASE("Set::operator-=: removes elements of other set", "[Set]") {
    Set accumulator = parse("{x, y}");
    accumulator -= parse("{y}");
    REQUIRE(accumulator == parse("{x}"));
}

TEST_CASE("Set::operator-=: self-application gives empty set", "[Set]") {
    Set accumulator = parse("{q, {r}}");
    accumulator -= accumulator;
    REQUIRE(accumulator.isEmpty());
}

TEST_CASE("Set::operator-=: subtracting subset removes it", "[Set]") {
    Set accumulator = parse("{{a}, {b}}");
    accumulator -= parse("{{a}}");
    REQUIRE(accumulator == parse("{{b}}"));
}

TEST_CASE("Set::operator-=: no common elements changes nothing", "[Set]") {
    Set accumulator = parse("{a}");
    accumulator -= parse("{b}");
    REQUIRE(accumulator == parse("{a}"));
}

TEST_CASE("Set::operator-: subtracting empty set changes nothing", "[Set]") {
    const Set first = parse("{a, {b}}");
    const Set result = first - Set();
    REQUIRE(result == first);
}

TEST_CASE("Set::operator-: operands stay unchanged", "[Set]") {
    const Set first = parse("{x, y}");
    const Set second = parse("{y}");
    const Set result = first - second;
    REQUIRE(result == parse("{x}"));
    REQUIRE(first.cardinality() == 2);
    REQUIRE(second.cardinality() == 1);
}

// ---------------------------------------------------------------- Set::powerSet

TEST_CASE("Set::powerSet: empty set gives set with empty set", "[Set]") {
    const Set powerSet = Set().powerSet();
    REQUIRE(powerSet == parse("{{}}"));
}

TEST_CASE("Set::powerSet: one atom gives 2 subsets", "[Set]") {
    const Set powerSet = parse("{a}").powerSet();
    REQUIRE(powerSet == parse("{{}, {a}}"));
}

TEST_CASE("Set::powerSet: two atoms give 4 subsets", "[Set]") {
    const Set powerSet = parse("{a, b}").powerSet();
    REQUIRE(powerSet.cardinality() == kPowerSetOfTwoCardinality);
}

TEST_CASE("Set::powerSet: three atoms give 8 subsets", "[Set]") {
    const Set powerSet = parse("{a, b, c}").powerSet();
    const Set expected = parse("{{}, {a}, {b}, {c}, {a, b}, {a, c}, {b, c}, {a, b, c}}");
    REQUIRE(powerSet.cardinality() == kPowerSetOfThreeCardinality);
    REQUIRE(powerSet == expected);
}

TEST_CASE("Set::powerSet: nested set stays a single element", "[Set]") {
    const Set powerSet = parse("{a, {b}}").powerSet();
    REQUIRE(powerSet == parse("{{}, {a}, {{b}}, {a, {b}}}"));
}

TEST_CASE("Set::powerSet: only nested sets", "[Set]") {
    const Set powerSet = parse("{{p}, {q}}").powerSet();
    REQUIRE(powerSet.cardinality() == kPowerSetOfTwoCardinality);
}

TEST_CASE("Set::powerSet: maximum allowed cardinality is accepted", "[Set]") {
    const Set source = makeNumberedSet(Set::kMaxPowerSetCardinality);
    const Set powerSet = source.powerSet();
    const std::size_t expectedCardinality = std::size_t{1} << Set::kMaxPowerSetCardinality;
    REQUIRE(powerSet.cardinality() == expectedCardinality);
}

TEST_CASE("Set::powerSet: too large set throws length_error", "[Set]") {
    const Set source = makeNumberedSet(Set::kMaxPowerSetCardinality + 1);
    REQUIRE_THROWS_AS(source.powerSet(), std::length_error);
}

// ---------------------------------------------------------------- Set::toString / operator<<

TEST_CASE("Set::toString: empty set", "[Set]") {
    const Set set;
    REQUIRE(set.toString() == "{}");
}

TEST_CASE("operator<<: empty set", "[Set]") {
    REQUIRE(writeToString(Set()) == "{}");
}

TEST_CASE("operator<<: single atom", "[Set]") {
    REQUIRE(writeToString(parse("{a}")) == "{a}");
}

TEST_CASE("operator<<: two atoms are separated by comma and space", "[Set]") {
    REQUIRE(writeToString(parse("{a, b}")) == "{a, b}");
}

TEST_CASE("operator<<: empty subset", "[Set]") {
    REQUIRE(writeToString(parse("{{}}")) == "{{}}");
}

TEST_CASE("operator<<: atom and subset", "[Set]") {
    REQUIRE(writeToString(parse("{a, {b}}")) == "{a, {b}}");
}

TEST_CASE("operator<<: deep nesting", "[Set]") {
    REQUIRE(writeToString(parse("{a, {b, {c}}}")) == "{a, {b, {c}}}");
}

// ---------------------------------------------------------------- Set::fromString: valid

TEST_CASE("Set::fromString: empty braces", "[Set]") {
    const Set set = Set::fromString("{}");
    REQUIRE(set.isEmpty());
}

TEST_CASE("Set::fromString: spaces inside empty braces", "[Set]") {
    const Set inner = Set::fromString("{ }");
    const Set outer = Set::fromString("  {}  ");
    REQUIRE(inner.isEmpty());
    REQUIRE(outer.isEmpty());
}

TEST_CASE("Set::fromString: single atom", "[Set]") {
    const Set set = Set::fromString("{a}");
    REQUIRE(set["a"]);
    REQUIRE(set.cardinality() == 1);
}

TEST_CASE("Set::fromString: without spaces after comma", "[Set]") {
    const Set set = Set::fromString("{a,b}");
    REQUIRE(set["a"]);
    REQUIRE(set["b"]);
}

TEST_CASE("Set::fromString: with extra spaces", "[Set]") {
    const Set set = Set::fromString("  {  a ,b,  c }  ");
    REQUIRE(set == parse("{a, b, c}"));
}

TEST_CASE("Set::fromString: tabs and newlines are whitespace", "[Set]") {
    const Set set = Set::fromString("{\ta,\n b}");
    REQUIRE(set == parse("{a, b}"));
}

TEST_CASE("Set::fromString: duplicates are ignored", "[Set]") {
    const Set set = Set::fromString("{a, a, {b, a}, {a, b}}");
    REQUIRE(set.cardinality() == 2);
}

TEST_CASE("Set::fromString: nested subset", "[Set]") {
    const Set set = Set::fromString("{a, {b}}");
    REQUIRE(set.cardinality() == 2);
    REQUIRE(set[parse("{b}")]);
}

TEST_CASE("Set::fromString: empty subset inside", "[Set]") {
    const Set set = Set::fromString("{{}}");
    REQUIRE(set.cardinality() == 1);
    REQUIRE(set[Set()]);
}

TEST_CASE("Set::fromString: double nesting", "[Set]") {
    const Set set = Set::fromString("{a, {b, {c}}}");
    REQUIRE(set.cardinality() == 2);
    REQUIRE(set[parse("{b, {c}}")]);
}

TEST_CASE("Set::fromString: multi-character atoms", "[Set]") {
    const Set set = Set::fromString("{abc123}");
    REQUIRE(set["abc123"]);
}

TEST_CASE("Set::fromString: atom with inner space is one atom", "[Set]") {
    const Set set = Set::fromString("{a b}");
    REQUIRE(set.cardinality() == 1);
    REQUIRE(set["a b"]);
}

TEST_CASE("Set::fromString: example from the task", "[Set]") {
    const Set set = Set::fromString("{a, b, c, {a, b}, {}, {a, {c}}}");
    REQUIRE(set.cardinality() == kTaskExampleCardinality);
    REQUIRE(set[parse("{a, {c}}")]);
    REQUIRE(set[Set()]);
}

// ---------------------------------------------------------------- Set::fromString: invalid

TEST_CASE("Set::fromString: empty string throws", "[Set]") {
    requireParseFails("");
}

TEST_CASE("Set::fromString: blank string throws", "[Set]") {
    requireParseFails("   ");
}

TEST_CASE("Set::fromString: text without braces throws", "[Set]") {
    requireParseFails("abc");
}

TEST_CASE("Set::fromString: only opening brace throws", "[Set]") {
    requireParseFails("{");
}

TEST_CASE("Set::fromString: only closing brace throws", "[Set]") {
    requireParseFails("}");
}

TEST_CASE("Set::fromString: space then closing brace throws", "[Set]") {
    requireParseFails(" }");
}

TEST_CASE("Set::fromString: missing opening brace throws", "[Set]") {
    requireParseFails("a, b}");
}

TEST_CASE("Set::fromString: unclosed set throws", "[Set]") {
    requireParseFails("{a, b");
}

TEST_CASE("Set::fromString: unclosed single atom throws", "[Set]") {
    requireParseFails("{a");
}

TEST_CASE("Set::fromString: unclosed nested set throws", "[Set]") {
    requireParseFails("{{a}");
}

TEST_CASE("Set::fromString: unclosed outer set after nested one throws", "[Set]") {
    requireParseFails("{a, {b}");
}

TEST_CASE("Set::fromString: extra closing brace throws", "[Set]") {
    requireParseFails("{}}");
}

TEST_CASE("Set::fromString: trailing comma throws", "[Set]") {
    requireParseFails("{a,}");
}

TEST_CASE("Set::fromString: leading comma throws", "[Set]") {
    requireParseFails("{,a}");
}

TEST_CASE("Set::fromString: double comma throws", "[Set]") {
    requireParseFails("{a,,b}");
}

TEST_CASE("Set::fromString: only comma throws", "[Set]") {
    requireParseFails("{,}");
}

TEST_CASE("Set::fromString: garbage after set throws", "[Set]") {
    requireParseFails("{a} abc");
}

TEST_CASE("Set::fromString: garbage after nested set throws", "[Set]") {
    requireParseFails("{ {} x }");
}

TEST_CASE("Set::fromString: missing comma between subsets throws", "[Set]") {
    requireParseFails("{{a}{b}}");
}

// ---------------------------------------------------------------- operator>>

TEST_CASE("operator>>: simple set", "[Set]") {
    std::istringstream input("{a, b}");
    Set target;
    input >> target;
    REQUIRE_FALSE(input.fail());
    REQUIRE(target == parse("{a, b}"));
}

TEST_CASE("operator>>: empty set", "[Set]") {
    std::istringstream input("{}");
    Set target = parse("{old}");
    input >> target;
    REQUIRE(target.isEmpty());
}

TEST_CASE("operator>>: nested set", "[Set]") {
    std::istringstream input("{a, {b, c}}");
    Set target;
    input >> target;
    REQUIRE(target.cardinality() == 2);
}

TEST_CASE("operator>>: leading whitespace and trailing text are allowed", "[Set]") {
    std::istringstream input("  {a, {b}} tail");
    Set target;
    input >> target;
    REQUIRE_FALSE(input.fail());
    REQUIRE(target == parse("{a, {b}}"));
}

TEST_CASE("operator>>: two sets from one stream", "[Set]") {
    std::istringstream input("{a}\n{b}");
    Set first;
    Set second;
    input >> first;
    input >> second;
    REQUIRE(first == parse("{a}"));
    REQUIRE(second == parse("{b}"));
}

TEST_CASE("operator>>: output and input are mutually inverse", "[Set]") {
    const Set original = parse("{a, b, {a, b}, {}, {a, {c}}}");
    std::istringstream input(writeToString(original));
    Set restored;
    input >> restored;
    REQUIRE(restored == original);
}

TEST_CASE("operator>>: empty stream fails and keeps set", "[Set]") {
    requireReadFails("");
}

TEST_CASE("operator>>: text without braces fails and keeps set", "[Set]") {
    requireReadFails("abc");
}

TEST_CASE("operator>>: closing brace first fails and keeps set", "[Set]") {
    requireReadFails("}");
}

TEST_CASE("operator>>: unclosed set fails and keeps set", "[Set]") {
    requireReadFails("{a, b");
}

TEST_CASE("operator>>: invalid syntax inside balanced braces fails and keeps set", "[Set]") {
    requireReadFails("{a,,b}");
}