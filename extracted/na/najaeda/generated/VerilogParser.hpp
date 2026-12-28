// A Bison parser, made by GNU Bison 3.8.2.

// Skeleton interface for Bison LALR(1) parsers in C++

// Copyright (C) 2002-2015, 2018-2021 Free Software Foundation, Inc.

// This program is free software: you can redistribute it and/or modify
// it under the terms of the GNU General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.

// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU General Public License for more details.

// You should have received a copy of the GNU General Public License
// along with this program.  If not, see <https://www.gnu.org/licenses/>.

// As a special exception, you may create a larger work that contains
// part or all of the Bison parser skeleton and distribute that work
// under terms of your choice, so long as that work isn't itself a
// parser generator using the skeleton or a modified version thereof
// as a parser skeleton.  Alternatively, if you modify or redistribute
// the parser skeleton itself, you may (at your option) remove this
// special exception, which will cause the skeleton and the resulting
// Bison output files to be licensed under the GNU General Public
// License without this special exception.

// This special exception was added by the Free Software Foundation in
// version 2.2 of Bison.


/**
 ** \file /home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.hpp
 ** Define the naja::verilog::parser class.
 */

// C++ LALR(1) parser skeleton written by Akim Demaille.

// DO NOT RELY ON FEATURES THAT ARE NOT DOCUMENTED in the manual,
// especially those whose name start with YY_ or yy_.  They are
// private implementation details that can be changed or removed.

#ifndef YY_YY_HOME_RUNNER_WORK_NAJA_NAJA_THIRDPARTY_NAJA_VERILOG_BUILD_SRC_VERILOGPARSER_HPP_INCLUDED
# define YY_YY_HOME_RUNNER_WORK_NAJA_NAJA_THIRDPARTY_NAJA_VERILOG_BUILD_SRC_VERILOGPARSER_HPP_INCLUDED
// "%code requires" blocks.
#line 15 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"


  #include "VerilogTypes.h"
  namespace naja { namespace verilog {
    class VerilogScanner;
    class VerilogConstructor;
  }}

  namespace {
    using Instances = std::vector<std::string>;
  }

// The following definitions is missing when %locations isn't used
# ifndef YY_NULLPTR
#  if defined __cplusplus && 201103L <= __cplusplus
#   define YY_NULLPTR nullptr
#  else
#   define YY_NULLPTR 0
#  endif
# endif


#line 72 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.hpp"

# include <cassert>
# include <cstdlib> // std::abort
# include <iostream>
# include <stdexcept>
# include <string>
# include <vector>

#if defined __cplusplus
# define YY_CPLUSPLUS __cplusplus
#else
# define YY_CPLUSPLUS 199711L
#endif

// Support move semantics when possible.
#if 201103L <= YY_CPLUSPLUS
# define YY_MOVE           std::move
# define YY_MOVE_OR_COPY   move
# define YY_MOVE_REF(Type) Type&&
# define YY_RVREF(Type)    Type&&
# define YY_COPY(Type)     Type
#else
# define YY_MOVE
# define YY_MOVE_OR_COPY   copy
# define YY_MOVE_REF(Type) Type&
# define YY_RVREF(Type)    const Type&
# define YY_COPY(Type)     const Type&
#endif

// Support noexcept when possible.
#if 201103L <= YY_CPLUSPLUS
# define YY_NOEXCEPT noexcept
# define YY_NOTHROW
#else
# define YY_NOEXCEPT
# define YY_NOTHROW throw ()
#endif

// Support constexpr when possible.
#if 201703 <= YY_CPLUSPLUS
# define YY_CONSTEXPR constexpr
#else
# define YY_CONSTEXPR
#endif
# include "location.hh"
#include <typeinfo>
#ifndef YY_ASSERT
# include <cassert>
# define YY_ASSERT assert
#endif


#ifndef YY_ATTRIBUTE_PURE
# if defined __GNUC__ && 2 < __GNUC__ + (96 <= __GNUC_MINOR__)
#  define YY_ATTRIBUTE_PURE __attribute__ ((__pure__))
# else
#  define YY_ATTRIBUTE_PURE
# endif
#endif

#ifndef YY_ATTRIBUTE_UNUSED
# if defined __GNUC__ && 2 < __GNUC__ + (7 <= __GNUC_MINOR__)
#  define YY_ATTRIBUTE_UNUSED __attribute__ ((__unused__))
# else
#  define YY_ATTRIBUTE_UNUSED
# endif
#endif

/* Suppress unused-variable warnings by "using" E.  */
#if ! defined lint || defined __GNUC__
# define YY_USE(E) ((void) (E))
#else
# define YY_USE(E) /* empty */
#endif

/* Suppress an incorrect diagnostic about yylval being uninitialized.  */
#if defined __GNUC__ && ! defined __ICC && 406 <= __GNUC__ * 100 + __GNUC_MINOR__
# if __GNUC__ * 100 + __GNUC_MINOR__ < 407
#  define YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN                           \
    _Pragma ("GCC diagnostic push")                                     \
    _Pragma ("GCC diagnostic ignored \"-Wuninitialized\"")
# else
#  define YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN                           \
    _Pragma ("GCC diagnostic push")                                     \
    _Pragma ("GCC diagnostic ignored \"-Wuninitialized\"")              \
    _Pragma ("GCC diagnostic ignored \"-Wmaybe-uninitialized\"")
# endif
# define YY_IGNORE_MAYBE_UNINITIALIZED_END      \
    _Pragma ("GCC diagnostic pop")
#else
# define YY_INITIAL_VALUE(Value) Value
#endif
#ifndef YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
# define YY_IGNORE_MAYBE_UNINITIALIZED_BEGIN
# define YY_IGNORE_MAYBE_UNINITIALIZED_END
#endif
#ifndef YY_INITIAL_VALUE
# define YY_INITIAL_VALUE(Value) /* Nothing. */
#endif

#if defined __cplusplus && defined __GNUC__ && ! defined __ICC && 6 <= __GNUC__
# define YY_IGNORE_USELESS_CAST_BEGIN                          \
    _Pragma ("GCC diagnostic push")                            \
    _Pragma ("GCC diagnostic ignored \"-Wuseless-cast\"")
# define YY_IGNORE_USELESS_CAST_END            \
    _Pragma ("GCC diagnostic pop")
#endif
#ifndef YY_IGNORE_USELESS_CAST_BEGIN
# define YY_IGNORE_USELESS_CAST_BEGIN
# define YY_IGNORE_USELESS_CAST_END
#endif

# ifndef YY_CAST
#  ifdef __cplusplus
#   define YY_CAST(Type, Val) static_cast<Type> (Val)
#   define YY_REINTERPRET_CAST(Type, Val) reinterpret_cast<Type> (Val)
#  else
#   define YY_CAST(Type, Val) ((Type) (Val))
#   define YY_REINTERPRET_CAST(Type, Val) ((Type) (Val))
#  endif
# endif
# ifndef YY_NULLPTR
#  if defined __cplusplus
#   if 201103L <= __cplusplus
#    define YY_NULLPTR nullptr
#   else
#    define YY_NULLPTR 0
#   endif
#  else
#   define YY_NULLPTR ((void*)0)
#  endif
# endif

/* Debug traces.  */
#ifndef YYDEBUG
# define YYDEBUG 1
#endif

#line 9 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
namespace naja { namespace verilog {
#line 213 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.hpp"




  /// A Bison parser.
  class VerilogParser
  {
  public:
#ifdef YYSTYPE
# ifdef __GNUC__
#  pragma GCC message "bison: do not #define YYSTYPE in C++, use %define api.value.type"
# endif
    typedef YYSTYPE value_type;
#else
  /// A buffer to store and retrieve objects.
  ///
  /// Sort of a variant, but does not keep track of the nature
  /// of the stored data, since that knowledge is available
  /// via the current parser state.
  class value_type
  {
  public:
    /// Type of *this.
    typedef value_type self_type;

    /// Empty construction.
    value_type () YY_NOEXCEPT
      : yyraw_ ()
      , yytypeid_ (YY_NULLPTR)
    {}

    /// Construct and fill.
    template <typename T>
    value_type (YY_RVREF (T) t)
      : yytypeid_ (&typeid (T))
    {
      YY_ASSERT (sizeof (T) <= size);
      new (yyas_<T> ()) T (YY_MOVE (t));
    }

#if 201103L <= YY_CPLUSPLUS
    /// Non copyable.
    value_type (const self_type&) = delete;
    /// Non copyable.
    self_type& operator= (const self_type&) = delete;
#endif

    /// Destruction, allowed only if empty.
    ~value_type () YY_NOEXCEPT
    {
      YY_ASSERT (!yytypeid_);
    }

# if 201103L <= YY_CPLUSPLUS
    /// Instantiate a \a T in here from \a t.
    template <typename T, typename... U>
    T&
    emplace (U&&... u)
    {
      YY_ASSERT (!yytypeid_);
      YY_ASSERT (sizeof (T) <= size);
      yytypeid_ = & typeid (T);
      return *new (yyas_<T> ()) T (std::forward <U>(u)...);
    }
# else
    /// Instantiate an empty \a T in here.
    template <typename T>
    T&
    emplace ()
    {
      YY_ASSERT (!yytypeid_);
      YY_ASSERT (sizeof (T) <= size);
      yytypeid_ = & typeid (T);
      return *new (yyas_<T> ()) T ();
    }

    /// Instantiate a \a T in here from \a t.
    template <typename T>
    T&
    emplace (const T& t)
    {
      YY_ASSERT (!yytypeid_);
      YY_ASSERT (sizeof (T) <= size);
      yytypeid_ = & typeid (T);
      return *new (yyas_<T> ()) T (t);
    }
# endif

    /// Instantiate an empty \a T in here.
    /// Obsolete, use emplace.
    template <typename T>
    T&
    build ()
    {
      return emplace<T> ();
    }

    /// Instantiate a \a T in here from \a t.
    /// Obsolete, use emplace.
    template <typename T>
    T&
    build (const T& t)
    {
      return emplace<T> (t);
    }

    /// Accessor to a built \a T.
    template <typename T>
    T&
    as () YY_NOEXCEPT
    {
      YY_ASSERT (yytypeid_);
      YY_ASSERT (*yytypeid_ == typeid (T));
      YY_ASSERT (sizeof (T) <= size);
      return *yyas_<T> ();
    }

    /// Const accessor to a built \a T (for %printer).
    template <typename T>
    const T&
    as () const YY_NOEXCEPT
    {
      YY_ASSERT (yytypeid_);
      YY_ASSERT (*yytypeid_ == typeid (T));
      YY_ASSERT (sizeof (T) <= size);
      return *yyas_<T> ();
    }

    /// Swap the content with \a that, of same type.
    ///
    /// Both variants must be built beforehand, because swapping the actual
    /// data requires reading it (with as()), and this is not possible on
    /// unconstructed variants: it would require some dynamic testing, which
    /// should not be the variant's responsibility.
    /// Swapping between built and (possibly) non-built is done with
    /// self_type::move ().
    template <typename T>
    void
    swap (self_type& that) YY_NOEXCEPT
    {
      YY_ASSERT (yytypeid_);
      YY_ASSERT (*yytypeid_ == *that.yytypeid_);
      std::swap (as<T> (), that.as<T> ());
    }

    /// Move the content of \a that to this.
    ///
    /// Destroys \a that.
    template <typename T>
    void
    move (self_type& that)
    {
# if 201103L <= YY_CPLUSPLUS
      emplace<T> (std::move (that.as<T> ()));
# else
      emplace<T> ();
      swap<T> (that);
# endif
      that.destroy<T> ();
    }

# if 201103L <= YY_CPLUSPLUS
    /// Move the content of \a that to this.
    template <typename T>
    void
    move (self_type&& that)
    {
      emplace<T> (std::move (that.as<T> ()));
      that.destroy<T> ();
    }
#endif

    /// Copy the content of \a that to this.
    template <typename T>
    void
    copy (const self_type& that)
    {
      emplace<T> (that.as<T> ());
    }

    /// Destroy the stored \a T.
    template <typename T>
    void
    destroy ()
    {
      as<T> ().~T ();
      yytypeid_ = YY_NULLPTR;
    }

  private:
#if YY_CPLUSPLUS < 201103L
    /// Non copyable.
    value_type (const self_type&);
    /// Non copyable.
    self_type& operator= (const self_type&);
#endif

    /// Accessor to raw memory as \a T.
    template <typename T>
    T*
    yyas_ () YY_NOEXCEPT
    {
      void *yyp = yyraw_;
      return static_cast<T*> (yyp);
     }

    /// Const accessor to raw memory as \a T.
    template <typename T>
    const T*
    yyas_ () const YY_NOEXCEPT
    {
      const void *yyp = yyraw_;
      return static_cast<const T*> (yyp);
     }

    /// An auxiliary type to compute the largest semantic type.
    union union_type
    {
      // signed.opt
      char dummy1[sizeof (bool)];

      // attr_spec
      char dummy2[sizeof (naja::verilog::Attribute)];

      // list_of_expressions
      // concatenation
      char dummy3[sizeof (naja::verilog::Concatenation::Expressions)];

      // constant_primary
      // constant_expression
      // constant_mintypmax_expression
      // attr_spec_value
      char dummy4[sizeof (naja::verilog::ConstantExpression)];

      // primary
      // expression
      // expression.opt
      // mintypmax_expression
      // mintypmax_expression.opt
      char dummy5[sizeof (naja::verilog::Expression)];

      // n_input_gatetype
      // n_output_gatetype
      char dummy6[sizeof (naja::verilog::GateType)];

      // identifier
      // hierarchical_net_identifier
      // net_identifier
      // port_identifier
      // name_of_module_instance
      // module_instance
      // parameter_identifier
      // module_identifier
      // name_of_gate_instance.opt
      char dummy7[sizeof (naja::verilog::Identifier)];

      // hierarchical_parameter_identifier
      // list_of_identifiers
      // hierarchical_identifier
      char dummy8[sizeof (naja::verilog::Identifiers)];

      // net_type
      char dummy9[sizeof (naja::verilog::Net::Type)];

      // number
      char dummy10[sizeof (naja::verilog::Number)];

      // port_declaration
      char dummy11[sizeof (naja::verilog::Port)];

      // port_type_io
      char dummy12[sizeof (naja::verilog::Port::Direction)];

      // internal_ports_declaration
      char dummy13[sizeof (naja::verilog::Ports)];

      // range
      // range.opt
      // constant_range_expression.opt
      char dummy14[sizeof (naja::verilog::Range)];

      // net_lvalue
      // list_of_net_lvalues
      char dummy15[sizeof (naja::verilog::RangeIdentifiers)];

      // IDENTIFIER_TK
      // ESCAPED_IDENTIFIER_TK
      // STRING_TK
      // CONSTVAL_TK
      // BASE_TK
      // BASED_CONSTVAL_TK
      // SIGN_TK
      // unary_operator
      char dummy16[sizeof (std::string)];
    };

    /// The size of the largest semantic type.
    enum { size = sizeof (union_type) };

    /// A buffer to store semantic values.
    union
    {
      /// Strongest alignment constraints.
      long double yyalign_me_;
      /// A buffer large enough to store any of the semantic values.
      char yyraw_[size];
    };

    /// Whether the content is built: if defined, the name of the stored type.
    const std::type_info *yytypeid_;
  };

#endif
    /// Backward compatibility (Bison 3.8).
    typedef value_type semantic_type;

    /// Symbol locations.
    typedef location location_type;

    /// Syntax errors thrown from user actions.
    struct syntax_error : std::runtime_error
    {
      syntax_error (const location_type& l, const std::string& m)
        : std::runtime_error (m)
        , location (l)
      {}

      syntax_error (const syntax_error& s)
        : std::runtime_error (s.what ())
        , location (s.location)
      {}

      ~syntax_error () YY_NOEXCEPT YY_NOTHROW;

      location_type location;
    };

    /// Token kinds.
    struct token
    {
      enum token_kind_type
      {
        YYEMPTY = -2,
    END = 0,                       // "end of file"
    YYerror = 256,                 // error
    YYUNDEF = 257,                 // "invalid token"
    MODULE_KW = 258,               // MODULE_KW
    ENDMODULE_KW = 259,            // ENDMODULE_KW
    INOUT_KW = 260,                // INOUT_KW
    INPUT_KW = 261,                // INPUT_KW
    OUTPUT_KW = 262,               // OUTPUT_KW
    SUPPLY0_KW = 263,              // SUPPLY0_KW
    SUPPLY1_KW = 264,              // SUPPLY1_KW
    WIRE_KW = 265,                 // WIRE_KW
    SIGNED_KW = 266,               // SIGNED_KW
    ASSIGN_KW = 267,               // ASSIGN_KW
    PARAMETER_KW = 268,            // PARAMETER_KW
    DEFPARAM_KW = 269,             // DEFPARAM_KW
    AND_KW = 270,                  // AND_KW
    NAND_KW = 271,                 // NAND_KW
    OR_KW = 272,                   // OR_KW
    NOR_KW = 273,                  // NOR_KW
    XOR_KW = 274,                  // XOR_KW
    XNOR_KW = 275,                 // XNOR_KW
    BUF_KW = 276,                  // BUF_KW
    NOT_KW = 277,                  // NOT_KW
    IDENTIFIER_TK = 278,           // IDENTIFIER_TK
    ESCAPED_IDENTIFIER_TK = 279,   // ESCAPED_IDENTIFIER_TK
    STRING_TK = 280,               // STRING_TK
    CONSTVAL_TK = 281,             // CONSTVAL_TK
    BASE_TK = 282,                 // BASE_TK
    BASED_CONSTVAL_TK = 283,       // BASED_CONSTVAL_TK
    SIGN_TK = 284                  // SIGN_TK
      };
      /// Backward compatibility alias (Bison 3.6).
      typedef token_kind_type yytokentype;
    };

    /// Token kind, as returned by yylex.
    typedef token::token_kind_type token_kind_type;

    /// Backward compatibility alias (Bison 3.6).
    typedef token_kind_type token_type;

    /// Symbol kinds.
    struct symbol_kind
    {
      enum symbol_kind_type
      {
        YYNTOKENS = 43, ///< Number of tokens.
        S_YYEMPTY = -2,
        S_YYEOF = 0,                             // "end of file"
        S_YYerror = 1,                           // error
        S_YYUNDEF = 2,                           // "invalid token"
        S_MODULE_KW = 3,                         // MODULE_KW
        S_ENDMODULE_KW = 4,                      // ENDMODULE_KW
        S_INOUT_KW = 5,                          // INOUT_KW
        S_INPUT_KW = 6,                          // INPUT_KW
        S_OUTPUT_KW = 7,                         // OUTPUT_KW
        S_SUPPLY0_KW = 8,                        // SUPPLY0_KW
        S_SUPPLY1_KW = 9,                        // SUPPLY1_KW
        S_WIRE_KW = 10,                          // WIRE_KW
        S_SIGNED_KW = 11,                        // SIGNED_KW
        S_ASSIGN_KW = 12,                        // ASSIGN_KW
        S_PARAMETER_KW = 13,                     // PARAMETER_KW
        S_DEFPARAM_KW = 14,                      // DEFPARAM_KW
        S_AND_KW = 15,                           // AND_KW
        S_NAND_KW = 16,                          // NAND_KW
        S_OR_KW = 17,                            // OR_KW
        S_NOR_KW = 18,                           // NOR_KW
        S_XOR_KW = 19,                           // XOR_KW
        S_XNOR_KW = 20,                          // XNOR_KW
        S_BUF_KW = 21,                           // BUF_KW
        S_NOT_KW = 22,                           // NOT_KW
        S_IDENTIFIER_TK = 23,                    // IDENTIFIER_TK
        S_ESCAPED_IDENTIFIER_TK = 24,            // ESCAPED_IDENTIFIER_TK
        S_STRING_TK = 25,                        // STRING_TK
        S_CONSTVAL_TK = 26,                      // CONSTVAL_TK
        S_BASE_TK = 27,                          // BASE_TK
        S_BASED_CONSTVAL_TK = 28,                // BASED_CONSTVAL_TK
        S_SIGN_TK = 29,                          // SIGN_TK
        S_30_ = 30,                              // '['
        S_31_ = 31,                              // ':'
        S_32_ = 32,                              // ']'
        S_33_ = 33,                              // '='
        S_34_ = 34,                              // ';'
        S_35_ = 35,                              // '{'
        S_36_ = 36,                              // '}'
        S_37_ = 37,                              // ','
        S_38_ = 38,                              // '.'
        S_39_ = 39,                              // '('
        S_40_ = 40,                              // ')'
        S_41_ = 41,                              // '#'
        S_42_ = 42,                              // '*'
        S_YYACCEPT = 43,                         // $accept
        S_source_text = 44,                      // source_text
        S_list_of_descriptions = 45,             // list_of_descriptions
        S_description = 46,                      // description
        S_identifier = 47,                       // identifier
        S_primary = 48,                          // primary
        S_constant_primary = 49,                 // constant_primary
        S_unary_operator = 50,                   // unary_operator
        S_constant_expression = 51,              // constant_expression
        S_range = 52,                            // range
        S_53_range_opt = 53,                     // range.opt
        S_port_declaration = 54,                 // port_declaration
        S_internal_ports_declaration = 55,       // internal_ports_declaration
        S_port_type_io = 56,                     // port_type_io
        S_non_port_module_item = 57,             // non_port_module_item
        S_hierarchical_parameter_identifier = 58, // hierarchical_parameter_identifier
        S_constant_mintypmax_expression = 59,    // constant_mintypmax_expression
        S_defparam_assignment = 60,              // defparam_assignment
        S_list_of_defparam_assignments = 61,     // list_of_defparam_assignments
        S_parameter_override = 62,               // parameter_override
        S_hierarchical_net_identifier = 63,      // hierarchical_net_identifier
        S_net_lvalue = 64,                       // net_lvalue
        S_list_of_net_lvalues = 65,              // list_of_net_lvalues
        S_net_assignment = 66,                   // net_assignment
        S_list_of_net_assignments = 67,          // list_of_net_assignments
        S_continuous_assign = 68,                // continuous_assign
        S_module_or_generate_item = 69,          // module_or_generate_item
        S_module_or_generate_item_declaration = 70, // module_or_generate_item_declaration
        S_parameter_declaration = 71,            // parameter_declaration
        S_list_of_parameter_declarations = 72,   // list_of_parameter_declarations
        S_parameter_declaration_assignment = 73, // parameter_declaration_assignment
        S_net_declaration = 74,                  // net_declaration
        S_75_signed_opt = 75,                    // signed.opt
        S_list_of_identifiers = 76,              // list_of_identifiers
        S_net_identifier = 77,                   // net_identifier
        S_net_type = 78,                         // net_type
        S_list_of_module_instances = 79,         // list_of_module_instances
        S_number = 80,                           // number
        S_hierarchical_identifier = 81,          // hierarchical_identifier
        S_82_constant_range_expression_opt = 82, // constant_range_expression.opt
        S_list_of_expressions = 83,              // list_of_expressions
        S_concatenation = 84,                    // concatenation
        S_expression = 85,                       // expression
        S_86_expression_opt = 86,                // expression.opt
        S_ordered_port_connection = 87,          // ordered_port_connection
        S_list_of_ordered_port_connections = 88, // list_of_ordered_port_connections
        S_port_identifier = 89,                  // port_identifier
        S_named_port_connection = 90,            // named_port_connection
        S_list_of_named_port_connections = 91,   // list_of_named_port_connections
        S_list_of_port_connections = 92,         // list_of_port_connections
        S_93_1 = 93,                             // $@1
        S_94_list_of_port_connections_opt = 94,  // list_of_port_connections.opt
        S_name_of_module_instance = 95,          // name_of_module_instance
        S_module_instance = 96,                  // module_instance
        S_97_2 = 97,                             // $@2
        S_parameter_identifier = 98,             // parameter_identifier
        S_mintypmax_expression = 99,             // mintypmax_expression
        S_100_mintypmax_expression_opt = 100,    // mintypmax_expression.opt
        S_named_parameter_assignment = 101,      // named_parameter_assignment
        S_list_of_named_parameter_assignments = 102, // list_of_named_parameter_assignments
        S_list_of_parameter_assignments = 103,   // list_of_parameter_assignments
        S_parameter_value_assignment = 104,      // parameter_value_assignment
        S_module_instantiation = 105,            // module_instantiation
        S_106_3 = 106,                           // $@3
        S_module_identifier = 107,               // module_identifier
        S_port = 108,                            // port
        S_module_item = 109,                     // module_item
        S_list_of_module_items = 110,            // list_of_module_items
        S_111_list_of_module_items_opt = 111,    // list_of_module_items.opt
        S_module_arg = 112,                      // module_arg
        S_list_of_module_args = 113,             // list_of_module_args
        S_114_list_of_module_args_opt = 114,     // list_of_module_args.opt
        S_module_declaration = 115,              // module_declaration
        S_116_4 = 116,                           // $@4
        S_117_5 = 117,                           // $@5
        S_attr_spec_value = 118,                 // attr_spec_value
        S_attr_spec = 119,                       // attr_spec
        S_list_of_attr_spec = 120,               // list_of_attr_spec
        S_attribute_instance = 121,              // attribute_instance
        S_list_of_attribute_instance = 122,      // list_of_attribute_instance
        S_123_list_of_attribute_instance_opt = 123, // list_of_attribute_instance.opt
        S_124_name_of_gate_instance_opt = 124,   // name_of_gate_instance.opt
        S_input_terminal = 125,                  // input_terminal
        S_output_terminal = 126,                 // output_terminal
        S_list_of_input_terminals = 127,         // list_of_input_terminals
        S_n_input_gate_instance = 128,           // n_input_gate_instance
        S_129_6 = 129,                           // $@6
        S_n_output_gate_instance = 130,          // n_output_gate_instance
        S_131_7 = 131,                           // $@7
        S_list_of_n_output_gate_instances = 132, // list_of_n_output_gate_instances
        S_list_of_n_input_gate_instances = 133,  // list_of_n_input_gate_instances
        S_n_input_gatetype = 134,                // n_input_gatetype
        S_n_output_gatetype = 135,               // n_output_gatetype
        S_gate_instantiation = 136,              // gate_instantiation
        S_137_8 = 137,                           // $@8
        S_138_9 = 138,                           // $@9
        S_139_10 = 139,                          // $@10
        S_140_11 = 140                           // $@11
      };
    };

    /// (Internal) symbol kind.
    typedef symbol_kind::symbol_kind_type symbol_kind_type;

    /// The number of tokens.
    static const symbol_kind_type YYNTOKENS = symbol_kind::YYNTOKENS;

    /// A complete symbol.
    ///
    /// Expects its Base type to provide access to the symbol kind
    /// via kind ().
    ///
    /// Provide access to semantic value and location.
    template <typename Base>
    struct basic_symbol : Base
    {
      /// Alias to Base.
      typedef Base super_type;

      /// Default constructor.
      basic_symbol () YY_NOEXCEPT
        : value ()
        , location ()
      {}

#if 201103L <= YY_CPLUSPLUS
      /// Move constructor.
      basic_symbol (basic_symbol&& that)
        : Base (std::move (that))
        , value ()
        , location (std::move (that.location))
      {
        switch (this->kind ())
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.move< bool > (std::move (that.value));
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.move< naja::verilog::Attribute > (std::move (that.value));
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.move< naja::verilog::Concatenation::Expressions > (std::move (that.value));
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.move< naja::verilog::ConstantExpression > (std::move (that.value));
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.move< naja::verilog::Expression > (std::move (that.value));
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.move< naja::verilog::GateType > (std::move (that.value));
        break;

      case symbol_kind::S_identifier: // identifier
      case symbol_kind::S_hierarchical_net_identifier: // hierarchical_net_identifier
      case symbol_kind::S_net_identifier: // net_identifier
      case symbol_kind::S_port_identifier: // port_identifier
      case symbol_kind::S_name_of_module_instance: // name_of_module_instance
      case symbol_kind::S_module_instance: // module_instance
      case symbol_kind::S_parameter_identifier: // parameter_identifier
      case symbol_kind::S_module_identifier: // module_identifier
      case symbol_kind::S_124_name_of_gate_instance_opt: // name_of_gate_instance.opt
        value.move< naja::verilog::Identifier > (std::move (that.value));
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.move< naja::verilog::Identifiers > (std::move (that.value));
        break;

      case symbol_kind::S_net_type: // net_type
        value.move< naja::verilog::Net::Type > (std::move (that.value));
        break;

      case symbol_kind::S_number: // number
        value.move< naja::verilog::Number > (std::move (that.value));
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.move< naja::verilog::Port > (std::move (that.value));
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.move< naja::verilog::Port::Direction > (std::move (that.value));
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.move< naja::verilog::Ports > (std::move (that.value));
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.move< naja::verilog::Range > (std::move (that.value));
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.move< naja::verilog::RangeIdentifiers > (std::move (that.value));
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.move< std::string > (std::move (that.value));
        break;

      default:
        break;
    }

      }
#endif

      /// Copy constructor.
      basic_symbol (const basic_symbol& that);

      /// Constructors for typed symbols.
#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, location_type&& l)
        : Base (t)
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const location_type& l)
        : Base (t)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, bool&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const bool& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Attribute&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Attribute& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Concatenation::Expressions&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Concatenation::Expressions& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::ConstantExpression&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::ConstantExpression& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Expression&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Expression& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::GateType&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::GateType& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Identifier&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Identifier& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Identifiers&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Identifiers& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Net::Type&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Net::Type& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Number&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Number& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Port&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Port& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Port::Direction&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Port::Direction& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Ports&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Ports& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::Range&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::Range& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, naja::verilog::RangeIdentifiers&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const naja::verilog::RangeIdentifiers& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

#if 201103L <= YY_CPLUSPLUS
      basic_symbol (typename Base::kind_type t, std::string&& v, location_type&& l)
        : Base (t)
        , value (std::move (v))
        , location (std::move (l))
      {}
#else
      basic_symbol (typename Base::kind_type t, const std::string& v, const location_type& l)
        : Base (t)
        , value (v)
        , location (l)
      {}
#endif

      /// Destroy the symbol.
      ~basic_symbol ()
      {
        clear ();
      }



      /// Destroy contents, and record that is empty.
      void clear () YY_NOEXCEPT
      {
        // User destructor.
        symbol_kind_type yykind = this->kind ();
        basic_symbol<Base>& yysym = *this;
        (void) yysym;
        switch (yykind)
        {
       default:
          break;
        }

        // Value type destructor.
switch (yykind)
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.template destroy< bool > ();
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.template destroy< naja::verilog::Attribute > ();
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.template destroy< naja::verilog::Concatenation::Expressions > ();
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.template destroy< naja::verilog::ConstantExpression > ();
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.template destroy< naja::verilog::Expression > ();
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.template destroy< naja::verilog::GateType > ();
        break;

      case symbol_kind::S_identifier: // identifier
      case symbol_kind::S_hierarchical_net_identifier: // hierarchical_net_identifier
      case symbol_kind::S_net_identifier: // net_identifier
      case symbol_kind::S_port_identifier: // port_identifier
      case symbol_kind::S_name_of_module_instance: // name_of_module_instance
      case symbol_kind::S_module_instance: // module_instance
      case symbol_kind::S_parameter_identifier: // parameter_identifier
      case symbol_kind::S_module_identifier: // module_identifier
      case symbol_kind::S_124_name_of_gate_instance_opt: // name_of_gate_instance.opt
        value.template destroy< naja::verilog::Identifier > ();
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.template destroy< naja::verilog::Identifiers > ();
        break;

      case symbol_kind::S_net_type: // net_type
        value.template destroy< naja::verilog::Net::Type > ();
        break;

      case symbol_kind::S_number: // number
        value.template destroy< naja::verilog::Number > ();
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.template destroy< naja::verilog::Port > ();
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.template destroy< naja::verilog::Port::Direction > ();
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.template destroy< naja::verilog::Ports > ();
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.template destroy< naja::verilog::Range > ();
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.template destroy< naja::verilog::RangeIdentifiers > ();
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.template destroy< std::string > ();
        break;

      default:
        break;
    }

        Base::clear ();
      }

      /// The user-facing name of this symbol.
      std::string name () const YY_NOEXCEPT
      {
        return VerilogParser::symbol_name (this->kind ());
      }

      /// Backward compatibility (Bison 3.6).
      symbol_kind_type type_get () const YY_NOEXCEPT;

      /// Whether empty.
      bool empty () const YY_NOEXCEPT;

      /// Destructive move, \a s is emptied into this.
      void move (basic_symbol& s);

      /// The semantic value.
      value_type value;

      /// The location.
      location_type location;

    private:
#if YY_CPLUSPLUS < 201103L
      /// Assignment operator.
      basic_symbol& operator= (const basic_symbol& that);
#endif
    };

    /// Type access provider for token (enum) based symbols.
    struct by_kind
    {
      /// The symbol kind as needed by the constructor.
      typedef token_kind_type kind_type;

      /// Default constructor.
      by_kind () YY_NOEXCEPT;

#if 201103L <= YY_CPLUSPLUS
      /// Move constructor.
      by_kind (by_kind&& that) YY_NOEXCEPT;
#endif

      /// Copy constructor.
      by_kind (const by_kind& that) YY_NOEXCEPT;

      /// Constructor from (external) token numbers.
      by_kind (kind_type t) YY_NOEXCEPT;



      /// Record that this symbol is empty.
      void clear () YY_NOEXCEPT;

      /// Steal the symbol kind from \a that.
      void move (by_kind& that);

      /// The (internal) type number (corresponding to \a type).
      /// \a empty when empty.
      symbol_kind_type kind () const YY_NOEXCEPT;

      /// Backward compatibility (Bison 3.6).
      symbol_kind_type type_get () const YY_NOEXCEPT;

      /// The symbol kind.
      /// \a S_YYEMPTY when empty.
      symbol_kind_type kind_;
    };

    /// Backward compatibility for a private implementation detail (Bison 3.6).
    typedef by_kind by_type;

    /// "External" symbols: returned by the scanner.
    struct symbol_type : basic_symbol<by_kind>
    {
      /// Superclass.
      typedef basic_symbol<by_kind> super_type;

      /// Empty symbol.
      symbol_type () YY_NOEXCEPT {}

      /// Constructor for valueless symbols, and symbols from each type.
#if 201103L <= YY_CPLUSPLUS
      symbol_type (int tok, location_type l)
        : super_type (token_kind_type (tok), std::move (l))
#else
      symbol_type (int tok, const location_type& l)
        : super_type (token_kind_type (tok), l)
#endif
      {
#if !defined _MSC_VER || defined __clang__
        YY_ASSERT (tok == token::END
                   || (token::YYerror <= tok && tok <= token::NOT_KW)
                   || tok == 91
                   || tok == 58
                   || tok == 93
                   || tok == 61
                   || tok == 59
                   || tok == 123
                   || tok == 125
                   || tok == 44
                   || tok == 46
                   || (40 <= tok && tok <= 41)
                   || tok == 35
                   || tok == 42);
#endif
      }
#if 201103L <= YY_CPLUSPLUS
      symbol_type (int tok, std::string v, location_type l)
        : super_type (token_kind_type (tok), std::move (v), std::move (l))
#else
      symbol_type (int tok, const std::string& v, const location_type& l)
        : super_type (token_kind_type (tok), v, l)
#endif
      {
#if !defined _MSC_VER || defined __clang__
        YY_ASSERT ((token::IDENTIFIER_TK <= tok && tok <= token::SIGN_TK));
#endif
      }
    };

    /// Build a parser object.
    VerilogParser (VerilogScanner& scanner_yyarg, VerilogConstructor* constructor_yyarg);
    virtual ~VerilogParser ();

#if 201103L <= YY_CPLUSPLUS
    /// Non copyable.
    VerilogParser (const VerilogParser&) = delete;
    /// Non copyable.
    VerilogParser& operator= (const VerilogParser&) = delete;
#endif

    /// Parse.  An alias for parse ().
    /// \returns  0 iff parsing succeeded.
    int operator() ();

    /// Parse.
    /// \returns  0 iff parsing succeeded.
    virtual int parse ();

#if YYDEBUG
    /// The current debugging stream.
    std::ostream& debug_stream () const YY_ATTRIBUTE_PURE;
    /// Set the current debugging stream.
    void set_debug_stream (std::ostream &);

    /// Type for debugging levels.
    typedef int debug_level_type;
    /// The current debugging level.
    debug_level_type debug_level () const YY_ATTRIBUTE_PURE;
    /// Set the current debugging level.
    void set_debug_level (debug_level_type l);
#endif

    /// Report a syntax error.
    /// \param loc    where the syntax error is found.
    /// \param msg    a description of the syntax error.
    virtual void error (const location_type& loc, const std::string& msg);

    /// Report a syntax error.
    void error (const syntax_error& err);

    /// The user-facing name of the symbol whose (internal) number is
    /// YYSYMBOL.  No bounds checking.
    static std::string symbol_name (symbol_kind_type yysymbol);

    // Implementation of make_symbol for each token kind.
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_END (location_type l)
      {
        return symbol_type (token::END, std::move (l));
      }
#else
      static
      symbol_type
      make_END (const location_type& l)
      {
        return symbol_type (token::END, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_YYerror (location_type l)
      {
        return symbol_type (token::YYerror, std::move (l));
      }
#else
      static
      symbol_type
      make_YYerror (const location_type& l)
      {
        return symbol_type (token::YYerror, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_YYUNDEF (location_type l)
      {
        return symbol_type (token::YYUNDEF, std::move (l));
      }
#else
      static
      symbol_type
      make_YYUNDEF (const location_type& l)
      {
        return symbol_type (token::YYUNDEF, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_MODULE_KW (location_type l)
      {
        return symbol_type (token::MODULE_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_MODULE_KW (const location_type& l)
      {
        return symbol_type (token::MODULE_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_ENDMODULE_KW (location_type l)
      {
        return symbol_type (token::ENDMODULE_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_ENDMODULE_KW (const location_type& l)
      {
        return symbol_type (token::ENDMODULE_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_INOUT_KW (location_type l)
      {
        return symbol_type (token::INOUT_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_INOUT_KW (const location_type& l)
      {
        return symbol_type (token::INOUT_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_INPUT_KW (location_type l)
      {
        return symbol_type (token::INPUT_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_INPUT_KW (const location_type& l)
      {
        return symbol_type (token::INPUT_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_OUTPUT_KW (location_type l)
      {
        return symbol_type (token::OUTPUT_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_OUTPUT_KW (const location_type& l)
      {
        return symbol_type (token::OUTPUT_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_SUPPLY0_KW (location_type l)
      {
        return symbol_type (token::SUPPLY0_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_SUPPLY0_KW (const location_type& l)
      {
        return symbol_type (token::SUPPLY0_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_SUPPLY1_KW (location_type l)
      {
        return symbol_type (token::SUPPLY1_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_SUPPLY1_KW (const location_type& l)
      {
        return symbol_type (token::SUPPLY1_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_WIRE_KW (location_type l)
      {
        return symbol_type (token::WIRE_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_WIRE_KW (const location_type& l)
      {
        return symbol_type (token::WIRE_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_SIGNED_KW (location_type l)
      {
        return symbol_type (token::SIGNED_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_SIGNED_KW (const location_type& l)
      {
        return symbol_type (token::SIGNED_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_ASSIGN_KW (location_type l)
      {
        return symbol_type (token::ASSIGN_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_ASSIGN_KW (const location_type& l)
      {
        return symbol_type (token::ASSIGN_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_PARAMETER_KW (location_type l)
      {
        return symbol_type (token::PARAMETER_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_PARAMETER_KW (const location_type& l)
      {
        return symbol_type (token::PARAMETER_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_DEFPARAM_KW (location_type l)
      {
        return symbol_type (token::DEFPARAM_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_DEFPARAM_KW (const location_type& l)
      {
        return symbol_type (token::DEFPARAM_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_AND_KW (location_type l)
      {
        return symbol_type (token::AND_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_AND_KW (const location_type& l)
      {
        return symbol_type (token::AND_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_NAND_KW (location_type l)
      {
        return symbol_type (token::NAND_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_NAND_KW (const location_type& l)
      {
        return symbol_type (token::NAND_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_OR_KW (location_type l)
      {
        return symbol_type (token::OR_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_OR_KW (const location_type& l)
      {
        return symbol_type (token::OR_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_NOR_KW (location_type l)
      {
        return symbol_type (token::NOR_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_NOR_KW (const location_type& l)
      {
        return symbol_type (token::NOR_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_XOR_KW (location_type l)
      {
        return symbol_type (token::XOR_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_XOR_KW (const location_type& l)
      {
        return symbol_type (token::XOR_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_XNOR_KW (location_type l)
      {
        return symbol_type (token::XNOR_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_XNOR_KW (const location_type& l)
      {
        return symbol_type (token::XNOR_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_BUF_KW (location_type l)
      {
        return symbol_type (token::BUF_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_BUF_KW (const location_type& l)
      {
        return symbol_type (token::BUF_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_NOT_KW (location_type l)
      {
        return symbol_type (token::NOT_KW, std::move (l));
      }
#else
      static
      symbol_type
      make_NOT_KW (const location_type& l)
      {
        return symbol_type (token::NOT_KW, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_IDENTIFIER_TK (std::string v, location_type l)
      {
        return symbol_type (token::IDENTIFIER_TK, std::move (v), std::move (l));
      }
#else
      static
      symbol_type
      make_IDENTIFIER_TK (const std::string& v, const location_type& l)
      {
        return symbol_type (token::IDENTIFIER_TK, v, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_ESCAPED_IDENTIFIER_TK (std::string v, location_type l)
      {
        return symbol_type (token::ESCAPED_IDENTIFIER_TK, std::move (v), std::move (l));
      }
#else
      static
      symbol_type
      make_ESCAPED_IDENTIFIER_TK (const std::string& v, const location_type& l)
      {
        return symbol_type (token::ESCAPED_IDENTIFIER_TK, v, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_STRING_TK (std::string v, location_type l)
      {
        return symbol_type (token::STRING_TK, std::move (v), std::move (l));
      }
#else
      static
      symbol_type
      make_STRING_TK (const std::string& v, const location_type& l)
      {
        return symbol_type (token::STRING_TK, v, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_CONSTVAL_TK (std::string v, location_type l)
      {
        return symbol_type (token::CONSTVAL_TK, std::move (v), std::move (l));
      }
#else
      static
      symbol_type
      make_CONSTVAL_TK (const std::string& v, const location_type& l)
      {
        return symbol_type (token::CONSTVAL_TK, v, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_BASE_TK (std::string v, location_type l)
      {
        return symbol_type (token::BASE_TK, std::move (v), std::move (l));
      }
#else
      static
      symbol_type
      make_BASE_TK (const std::string& v, const location_type& l)
      {
        return symbol_type (token::BASE_TK, v, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_BASED_CONSTVAL_TK (std::string v, location_type l)
      {
        return symbol_type (token::BASED_CONSTVAL_TK, std::move (v), std::move (l));
      }
#else
      static
      symbol_type
      make_BASED_CONSTVAL_TK (const std::string& v, const location_type& l)
      {
        return symbol_type (token::BASED_CONSTVAL_TK, v, l);
      }
#endif
#if 201103L <= YY_CPLUSPLUS
      static
      symbol_type
      make_SIGN_TK (std::string v, location_type l)
      {
        return symbol_type (token::SIGN_TK, std::move (v), std::move (l));
      }
#else
      static
      symbol_type
      make_SIGN_TK (const std::string& v, const location_type& l)
      {
        return symbol_type (token::SIGN_TK, v, l);
      }
#endif


    class context
    {
    public:
      context (const VerilogParser& yyparser, const symbol_type& yyla);
      const symbol_type& lookahead () const YY_NOEXCEPT { return yyla_; }
      symbol_kind_type token () const YY_NOEXCEPT { return yyla_.kind (); }
      const location_type& location () const YY_NOEXCEPT { return yyla_.location; }

      /// Put in YYARG at most YYARGN of the expected tokens, and return the
      /// number of tokens stored in YYARG.  If YYARG is null, return the
      /// number of expected tokens (guaranteed to be less than YYNTOKENS).
      int expected_tokens (symbol_kind_type yyarg[], int yyargn) const;

    private:
      const VerilogParser& yyparser_;
      const symbol_type& yyla_;
    };

  private:
#if YY_CPLUSPLUS < 201103L
    /// Non copyable.
    VerilogParser (const VerilogParser&);
    /// Non copyable.
    VerilogParser& operator= (const VerilogParser&);
#endif


    /// Stored state numbers (used for stacks).
    typedef unsigned char state_type;

    /// The arguments of the error message.
    int yy_syntax_error_arguments_ (const context& yyctx,
                                    symbol_kind_type yyarg[], int yyargn) const;

    /// Generate an error message.
    /// \param yyctx     the context in which the error occurred.
    virtual std::string yysyntax_error_ (const context& yyctx) const;
    /// Compute post-reduction state.
    /// \param yystate   the current state
    /// \param yysym     the nonterminal to push on the stack
    static state_type yy_lr_goto_state_ (state_type yystate, int yysym);

    /// Whether the given \c yypact_ value indicates a defaulted state.
    /// \param yyvalue   the value to check
    static bool yy_pact_value_is_default_ (int yyvalue) YY_NOEXCEPT;

    /// Whether the given \c yytable_ value indicates a syntax error.
    /// \param yyvalue   the value to check
    static bool yy_table_value_is_error_ (int yyvalue) YY_NOEXCEPT;

    static const short yypact_ninf_;
    static const short yytable_ninf_;

    /// Convert a scanner token kind \a t to a symbol kind.
    /// In theory \a t should be a token_kind_type, but character literals
    /// are valid, yet not members of the token_kind_type enum.
    static symbol_kind_type yytranslate_ (int t) YY_NOEXCEPT;

    /// Convert the symbol name \a n to a form suitable for a diagnostic.
    static std::string yytnamerr_ (const char *yystr);

    /// For a symbol, its name in clear.
    static const char* const yytname_[];


    // Tables.
    // YYPACT[STATE-NUM] -- Index in YYTABLE of the portion describing
    // STATE-NUM.
    static const short yypact_[];

    // YYDEFACT[STATE-NUM] -- Default reduction number in state STATE-NUM.
    // Performed when YYTABLE does not specify something else to do.  Zero
    // means the default is an error.
    static const unsigned char yydefact_[];

    // YYPGOTO[NTERM-NUM].
    static const short yypgoto_[];

    // YYDEFGOTO[NTERM-NUM].
    static const unsigned char yydefgoto_[];

    // YYTABLE[YYPACT[STATE-NUM]] -- What to do in state STATE-NUM.  If
    // positive, shift that token.  If negative, reduce the rule whose
    // number is the opposite.  If YYTABLE_NINF, syntax error.
    static const short yytable_[];

    static const unsigned char yycheck_[];

    // YYSTOS[STATE-NUM] -- The symbol kind of the accessing symbol of
    // state STATE-NUM.
    static const unsigned char yystos_[];

    // YYR1[RULE-NUM] -- Symbol kind of the left-hand side of rule RULE-NUM.
    static const unsigned char yyr1_[];

    // YYR2[RULE-NUM] -- Number of symbols on the right-hand side of rule RULE-NUM.
    static const signed char yyr2_[];


#if YYDEBUG
    // YYRLINE[YYN] -- Source line where rule number YYN was defined.
    static const short yyrline_[];
    /// Report on the debug stream that the rule \a r is going to be reduced.
    virtual void yy_reduce_print_ (int r) const;
    /// Print the state stack on the debug stream.
    virtual void yy_stack_print_ () const;

    /// Debugging level.
    int yydebug_;
    /// Debug stream.
    std::ostream* yycdebug_;

    /// \brief Display a symbol kind, value and location.
    /// \param yyo    The output stream.
    /// \param yysym  The symbol.
    template <typename Base>
    void yy_print_ (std::ostream& yyo, const basic_symbol<Base>& yysym) const;
#endif

    /// \brief Reclaim the memory associated to a symbol.
    /// \param yymsg     Why this token is reclaimed.
    ///                  If null, print nothing.
    /// \param yysym     The symbol.
    template <typename Base>
    void yy_destroy_ (const char* yymsg, basic_symbol<Base>& yysym) const;

  private:
    /// Type access provider for state based symbols.
    struct by_state
    {
      /// Default constructor.
      by_state () YY_NOEXCEPT;

      /// The symbol kind as needed by the constructor.
      typedef state_type kind_type;

      /// Constructor.
      by_state (kind_type s) YY_NOEXCEPT;

      /// Copy constructor.
      by_state (const by_state& that) YY_NOEXCEPT;

      /// Record that this symbol is empty.
      void clear () YY_NOEXCEPT;

      /// Steal the symbol kind from \a that.
      void move (by_state& that);

      /// The symbol kind (corresponding to \a state).
      /// \a symbol_kind::S_YYEMPTY when empty.
      symbol_kind_type kind () const YY_NOEXCEPT;

      /// The state number used to denote an empty symbol.
      /// We use the initial state, as it does not have a value.
      enum { empty_state = 0 };

      /// The state.
      /// \a empty when empty.
      state_type state;
    };

    /// "Internal" symbol: element of the stack.
    struct stack_symbol_type : basic_symbol<by_state>
    {
      /// Superclass.
      typedef basic_symbol<by_state> super_type;
      /// Construct an empty symbol.
      stack_symbol_type ();
      /// Move or copy construction.
      stack_symbol_type (YY_RVREF (stack_symbol_type) that);
      /// Steal the contents from \a sym to build this.
      stack_symbol_type (state_type s, YY_MOVE_REF (symbol_type) sym);
#if YY_CPLUSPLUS < 201103L
      /// Assignment, needed by push_back by some old implementations.
      /// Moves the contents of that.
      stack_symbol_type& operator= (stack_symbol_type& that);

      /// Assignment, needed by push_back by other implementations.
      /// Needed by some other old implementations.
      stack_symbol_type& operator= (const stack_symbol_type& that);
#endif
    };

    /// A stack with random access from its top.
    template <typename T, typename S = std::vector<T> >
    class stack
    {
    public:
      // Hide our reversed order.
      typedef typename S::iterator iterator;
      typedef typename S::const_iterator const_iterator;
      typedef typename S::size_type size_type;
      typedef typename std::ptrdiff_t index_type;

      stack (size_type n = 200) YY_NOEXCEPT
        : seq_ (n)
      {}

#if 201103L <= YY_CPLUSPLUS
      /// Non copyable.
      stack (const stack&) = delete;
      /// Non copyable.
      stack& operator= (const stack&) = delete;
#endif

      /// Random access.
      ///
      /// Index 0 returns the topmost element.
      const T&
      operator[] (index_type i) const
      {
        return seq_[size_type (size () - 1 - i)];
      }

      /// Random access.
      ///
      /// Index 0 returns the topmost element.
      T&
      operator[] (index_type i)
      {
        return seq_[size_type (size () - 1 - i)];
      }

      /// Steal the contents of \a t.
      ///
      /// Close to move-semantics.
      void
      push (YY_MOVE_REF (T) t)
      {
        seq_.push_back (T ());
        operator[] (0).move (t);
      }

      /// Pop elements from the stack.
      void
      pop (std::ptrdiff_t n = 1) YY_NOEXCEPT
      {
        for (; 0 < n; --n)
          seq_.pop_back ();
      }

      /// Pop all elements from the stack.
      void
      clear () YY_NOEXCEPT
      {
        seq_.clear ();
      }

      /// Number of elements on the stack.
      index_type
      size () const YY_NOEXCEPT
      {
        return index_type (seq_.size ());
      }

      /// Iterator on top of the stack (going downwards).
      const_iterator
      begin () const YY_NOEXCEPT
      {
        return seq_.begin ();
      }

      /// Bottom of the stack.
      const_iterator
      end () const YY_NOEXCEPT
      {
        return seq_.end ();
      }

      /// Present a slice of the top of a stack.
      class slice
      {
      public:
        slice (const stack& stack, index_type range) YY_NOEXCEPT
          : stack_ (stack)
          , range_ (range)
        {}

        const T&
        operator[] (index_type i) const
        {
          return stack_[range_ - i];
        }

      private:
        const stack& stack_;
        index_type range_;
      };

    private:
#if YY_CPLUSPLUS < 201103L
      /// Non copyable.
      stack (const stack&);
      /// Non copyable.
      stack& operator= (const stack&);
#endif
      /// The wrapped container.
      S seq_;
    };


    /// Stack type.
    typedef stack<stack_symbol_type> stack_type;

    /// The stack.
    stack_type yystack_;

    /// Push a new state on the stack.
    /// \param m    a debug message to display
    ///             if null, no trace is output.
    /// \param sym  the symbol
    /// \warning the contents of \a s.value is stolen.
    void yypush_ (const char* m, YY_MOVE_REF (stack_symbol_type) sym);

    /// Push a new look ahead token on the state on the stack.
    /// \param m    a debug message to display
    ///             if null, no trace is output.
    /// \param s    the state
    /// \param sym  the symbol (for its value and location).
    /// \warning the contents of \a sym.value is stolen.
    void yypush_ (const char* m, state_type s, YY_MOVE_REF (symbol_type) sym);

    /// Pop \a n symbols from the stack.
    void yypop_ (int n = 1) YY_NOEXCEPT;

    /// Constants.
    enum
    {
      yylast_ = 212,     ///< Last index in yytable_.
      yynnts_ = 98,  ///< Number of nonterminal symbols.
      yyfinal_ = 10 ///< Termination state number.
    };


    // User arguments.
    VerilogScanner& scanner;
    VerilogConstructor* constructor;

  };


#line 9 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
} } // naja::verilog
#line 2207 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.hpp"




#endif // !YY_YY_HOME_RUNNER_WORK_NAJA_NAJA_THIRDPARTY_NAJA_VERILOG_BUILD_SRC_VERILOGPARSER_HPP_INCLUDED
