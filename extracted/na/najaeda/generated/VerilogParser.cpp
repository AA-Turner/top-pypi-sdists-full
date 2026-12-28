// A Bison parser, made by GNU Bison 3.8.2.

// Skeleton implementation for Bison LALR(1) parsers in C++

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

// DO NOT RELY ON FEATURES THAT ARE NOT DOCUMENTED in the manual,
// especially those whose name start with YY_ or yy_.  They are
// private implementation details that can be changed or removed.





#include "VerilogParser.hpp"


// Unqualified %code blocks.
#line 41 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"


#include <iostream>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <utility>

#include "VerilogException.h"

/* include for all driver functions */ 
#include "VerilogConstructor.h"
#include "VerilogScanner.h"


#undef yylex
#define yylex scanner.yylex

size_t portIndex = 0;

static naja::verilog::Number generateNumber(
  bool hasSize,
  const std::string& size,
  const std::string& base,
  const std::string& digits,
  int beginLine,
  int beginColumn,
  int endLine,
  int endColumn) {
  if (base.size() == 2) {
    //LCOV_EXCL_START
    if (not (base[0] == 's' || base[0] == 'S')) {
      //Following should not happen as long as lexer is correct
      //should this be replaced by an assertion ?
      std::ostringstream reason;
      reason << "Parser error: ";
      if (hasSize) {
        reason << "\'" << size << base << digits;
      } else {
        reason << "\'" << base << digits; 
      }
      reason << " is not a valid number: wrong signed character.\n"
        << "  begin at line " << beginLine <<  " col " << beginColumn  << '\n' 
        << "  end   at line " << endLine <<  " col " << endColumn << "\n";
      throw naja::verilog::VerilogException(reason.str());
    }
    //LCOV_EXCL_STOP
    if (hasSize) {
      return naja::verilog::Number(size, true, base[1], digits);
    } else {
      return naja::verilog::Number(true, base[1], digits);
    }
  } else if (base.size() == 1) {
    if (hasSize) {
      return naja::verilog::Number(size, false, base[0], digits);
    } else {
      return naja::verilog::Number(false, base[0], digits);
    }
  } else {
    //LCOV_EXCL_START
    //Same as previously: should not be accessible, as this is filtered by lexer.
    std::ostringstream reason;
    reason << "Parser error: ";
    if (hasSize) {
        reason << "\'" << size << base << digits;
    } else {
        reason << "\'" << base << digits; 
    }
    reason << " is not a valid number\n"
      << "  begin at line " << beginLine <<  " col " << beginColumn  << '\n' 
      << "  end   at line " << endLine <<  " col " << endColumn << "\n";
    throw naja::verilog::VerilogException(reason.str());
  }
  //LCOV_EXCL_STOP
}


#line 124 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"


#ifndef YY_
# if defined YYENABLE_NLS && YYENABLE_NLS
#  if ENABLE_NLS
#   include <libintl.h> // FIXME: INFRINGES ON USER NAME SPACE.
#   define YY_(msgid) dgettext ("bison-runtime", msgid)
#  endif
# endif
# ifndef YY_
#  define YY_(msgid) msgid
# endif
#endif


// Whether we are compiled with exception support.
#ifndef YY_EXCEPTIONS
# if defined __GNUC__ && !defined __EXCEPTIONS
#  define YY_EXCEPTIONS 0
# else
#  define YY_EXCEPTIONS 1
# endif
#endif

#define YYRHSLOC(Rhs, K) ((Rhs)[K].location)
/* YYLLOC_DEFAULT -- Set CURRENT to span from RHS[1] to RHS[N].
   If N is 0, then set CURRENT to the empty location which ends
   the previous symbol: RHS[0] (always defined).  */

# ifndef YYLLOC_DEFAULT
#  define YYLLOC_DEFAULT(Current, Rhs, N)                               \
    do                                                                  \
      if (N)                                                            \
        {                                                               \
          (Current).begin  = YYRHSLOC (Rhs, 1).begin;                   \
          (Current).end    = YYRHSLOC (Rhs, N).end;                     \
        }                                                               \
      else                                                              \
        {                                                               \
          (Current).begin = (Current).end = YYRHSLOC (Rhs, 0).end;      \
        }                                                               \
    while (false)
# endif


// Enable debugging if requested.
#if YYDEBUG

// A pseudo ostream that takes yydebug_ into account.
# define YYCDEBUG if (yydebug_) (*yycdebug_)

# define YY_SYMBOL_PRINT(Title, Symbol)         \
  do {                                          \
    if (yydebug_)                               \
    {                                           \
      *yycdebug_ << Title << ' ';               \
      yy_print_ (*yycdebug_, Symbol);           \
      *yycdebug_ << '\n';                       \
    }                                           \
  } while (false)

# define YY_REDUCE_PRINT(Rule)          \
  do {                                  \
    if (yydebug_)                       \
      yy_reduce_print_ (Rule);          \
  } while (false)

# define YY_STACK_PRINT()               \
  do {                                  \
    if (yydebug_)                       \
      yy_stack_print_ ();                \
  } while (false)

#else // !YYDEBUG

# define YYCDEBUG if (false) std::cerr
# define YY_SYMBOL_PRINT(Title, Symbol)  YY_USE (Symbol)
# define YY_REDUCE_PRINT(Rule)           static_cast<void> (0)
# define YY_STACK_PRINT()                static_cast<void> (0)

#endif // !YYDEBUG

#define yyerrok         (yyerrstatus_ = 0)
#define yyclearin       (yyla.clear ())

#define YYACCEPT        goto yyacceptlab
#define YYABORT         goto yyabortlab
#define YYERROR         goto yyerrorlab
#define YYRECOVERING()  (!!yyerrstatus_)

#line 9 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
namespace naja { namespace verilog {
#line 217 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"

  /// Build a parser object.
  VerilogParser::VerilogParser (VerilogScanner& scanner_yyarg, VerilogConstructor* constructor_yyarg)
#if YYDEBUG
    : yydebug_ (false),
      yycdebug_ (&std::cerr),
#else
    :
#endif
      scanner (scanner_yyarg),
      constructor (constructor_yyarg)
  {}

  VerilogParser::~VerilogParser ()
  {}

  VerilogParser::syntax_error::~syntax_error () YY_NOEXCEPT YY_NOTHROW
  {}

  /*---------.
  | symbol.  |
  `---------*/

  // basic_symbol.
  template <typename Base>
  VerilogParser::basic_symbol<Base>::basic_symbol (const basic_symbol& that)
    : Base (that)
    , value ()
    , location (that.location)
  {
    switch (this->kind ())
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.copy< bool > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.copy< naja::verilog::Attribute > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.copy< naja::verilog::Concatenation::Expressions > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.copy< naja::verilog::ConstantExpression > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.copy< naja::verilog::Expression > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.copy< naja::verilog::GateType > (YY_MOVE (that.value));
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
        value.copy< naja::verilog::Identifier > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.copy< naja::verilog::Identifiers > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_net_type: // net_type
        value.copy< naja::verilog::Net::Type > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_number: // number
        value.copy< naja::verilog::Number > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.copy< naja::verilog::Port > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.copy< naja::verilog::Port::Direction > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.copy< naja::verilog::Ports > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.copy< naja::verilog::Range > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.copy< naja::verilog::RangeIdentifiers > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.copy< std::string > (YY_MOVE (that.value));
        break;

      default:
        break;
    }

  }




  template <typename Base>
  VerilogParser::symbol_kind_type
  VerilogParser::basic_symbol<Base>::type_get () const YY_NOEXCEPT
  {
    return this->kind ();
  }


  template <typename Base>
  bool
  VerilogParser::basic_symbol<Base>::empty () const YY_NOEXCEPT
  {
    return this->kind () == symbol_kind::S_YYEMPTY;
  }

  template <typename Base>
  void
  VerilogParser::basic_symbol<Base>::move (basic_symbol& s)
  {
    super_type::move (s);
    switch (this->kind ())
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.move< bool > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.move< naja::verilog::Attribute > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.move< naja::verilog::Concatenation::Expressions > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.move< naja::verilog::ConstantExpression > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.move< naja::verilog::Expression > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.move< naja::verilog::GateType > (YY_MOVE (s.value));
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
        value.move< naja::verilog::Identifier > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.move< naja::verilog::Identifiers > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_net_type: // net_type
        value.move< naja::verilog::Net::Type > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_number: // number
        value.move< naja::verilog::Number > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.move< naja::verilog::Port > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.move< naja::verilog::Port::Direction > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.move< naja::verilog::Ports > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.move< naja::verilog::Range > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.move< naja::verilog::RangeIdentifiers > (YY_MOVE (s.value));
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.move< std::string > (YY_MOVE (s.value));
        break;

      default:
        break;
    }

    location = YY_MOVE (s.location);
  }

  // by_kind.
  VerilogParser::by_kind::by_kind () YY_NOEXCEPT
    : kind_ (symbol_kind::S_YYEMPTY)
  {}

#if 201103L <= YY_CPLUSPLUS
  VerilogParser::by_kind::by_kind (by_kind&& that) YY_NOEXCEPT
    : kind_ (that.kind_)
  {
    that.clear ();
  }
#endif

  VerilogParser::by_kind::by_kind (const by_kind& that) YY_NOEXCEPT
    : kind_ (that.kind_)
  {}

  VerilogParser::by_kind::by_kind (token_kind_type t) YY_NOEXCEPT
    : kind_ (yytranslate_ (t))
  {}



  void
  VerilogParser::by_kind::clear () YY_NOEXCEPT
  {
    kind_ = symbol_kind::S_YYEMPTY;
  }

  void
  VerilogParser::by_kind::move (by_kind& that)
  {
    kind_ = that.kind_;
    that.clear ();
  }

  VerilogParser::symbol_kind_type
  VerilogParser::by_kind::kind () const YY_NOEXCEPT
  {
    return kind_;
  }


  VerilogParser::symbol_kind_type
  VerilogParser::by_kind::type_get () const YY_NOEXCEPT
  {
    return this->kind ();
  }



  // by_state.
  VerilogParser::by_state::by_state () YY_NOEXCEPT
    : state (empty_state)
  {}

  VerilogParser::by_state::by_state (const by_state& that) YY_NOEXCEPT
    : state (that.state)
  {}

  void
  VerilogParser::by_state::clear () YY_NOEXCEPT
  {
    state = empty_state;
  }

  void
  VerilogParser::by_state::move (by_state& that)
  {
    state = that.state;
    that.clear ();
  }

  VerilogParser::by_state::by_state (state_type s) YY_NOEXCEPT
    : state (s)
  {}

  VerilogParser::symbol_kind_type
  VerilogParser::by_state::kind () const YY_NOEXCEPT
  {
    if (state == empty_state)
      return symbol_kind::S_YYEMPTY;
    else
      return YY_CAST (symbol_kind_type, yystos_[+state]);
  }

  VerilogParser::stack_symbol_type::stack_symbol_type ()
  {}

  VerilogParser::stack_symbol_type::stack_symbol_type (YY_RVREF (stack_symbol_type) that)
    : super_type (YY_MOVE (that.state), YY_MOVE (that.location))
  {
    switch (that.kind ())
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.YY_MOVE_OR_COPY< bool > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.YY_MOVE_OR_COPY< naja::verilog::Attribute > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.YY_MOVE_OR_COPY< naja::verilog::Concatenation::Expressions > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.YY_MOVE_OR_COPY< naja::verilog::ConstantExpression > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.YY_MOVE_OR_COPY< naja::verilog::Expression > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.YY_MOVE_OR_COPY< naja::verilog::GateType > (YY_MOVE (that.value));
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
        value.YY_MOVE_OR_COPY< naja::verilog::Identifier > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.YY_MOVE_OR_COPY< naja::verilog::Identifiers > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_net_type: // net_type
        value.YY_MOVE_OR_COPY< naja::verilog::Net::Type > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_number: // number
        value.YY_MOVE_OR_COPY< naja::verilog::Number > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.YY_MOVE_OR_COPY< naja::verilog::Port > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.YY_MOVE_OR_COPY< naja::verilog::Port::Direction > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.YY_MOVE_OR_COPY< naja::verilog::Ports > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.YY_MOVE_OR_COPY< naja::verilog::Range > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.YY_MOVE_OR_COPY< naja::verilog::RangeIdentifiers > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.YY_MOVE_OR_COPY< std::string > (YY_MOVE (that.value));
        break;

      default:
        break;
    }

#if 201103L <= YY_CPLUSPLUS
    // that is emptied.
    that.state = empty_state;
#endif
  }

  VerilogParser::stack_symbol_type::stack_symbol_type (state_type s, YY_MOVE_REF (symbol_type) that)
    : super_type (s, YY_MOVE (that.location))
  {
    switch (that.kind ())
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.move< bool > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.move< naja::verilog::Attribute > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.move< naja::verilog::Concatenation::Expressions > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.move< naja::verilog::ConstantExpression > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.move< naja::verilog::Expression > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.move< naja::verilog::GateType > (YY_MOVE (that.value));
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
        value.move< naja::verilog::Identifier > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.move< naja::verilog::Identifiers > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_net_type: // net_type
        value.move< naja::verilog::Net::Type > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_number: // number
        value.move< naja::verilog::Number > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.move< naja::verilog::Port > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.move< naja::verilog::Port::Direction > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.move< naja::verilog::Ports > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.move< naja::verilog::Range > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.move< naja::verilog::RangeIdentifiers > (YY_MOVE (that.value));
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.move< std::string > (YY_MOVE (that.value));
        break;

      default:
        break;
    }

    // that is emptied.
    that.kind_ = symbol_kind::S_YYEMPTY;
  }

#if YY_CPLUSPLUS < 201103L
  VerilogParser::stack_symbol_type&
  VerilogParser::stack_symbol_type::operator= (const stack_symbol_type& that)
  {
    state = that.state;
    switch (that.kind ())
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.copy< bool > (that.value);
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.copy< naja::verilog::Attribute > (that.value);
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.copy< naja::verilog::Concatenation::Expressions > (that.value);
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.copy< naja::verilog::ConstantExpression > (that.value);
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.copy< naja::verilog::Expression > (that.value);
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.copy< naja::verilog::GateType > (that.value);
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
        value.copy< naja::verilog::Identifier > (that.value);
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.copy< naja::verilog::Identifiers > (that.value);
        break;

      case symbol_kind::S_net_type: // net_type
        value.copy< naja::verilog::Net::Type > (that.value);
        break;

      case symbol_kind::S_number: // number
        value.copy< naja::verilog::Number > (that.value);
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.copy< naja::verilog::Port > (that.value);
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.copy< naja::verilog::Port::Direction > (that.value);
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.copy< naja::verilog::Ports > (that.value);
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.copy< naja::verilog::Range > (that.value);
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.copy< naja::verilog::RangeIdentifiers > (that.value);
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.copy< std::string > (that.value);
        break;

      default:
        break;
    }

    location = that.location;
    return *this;
  }

  VerilogParser::stack_symbol_type&
  VerilogParser::stack_symbol_type::operator= (stack_symbol_type& that)
  {
    state = that.state;
    switch (that.kind ())
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        value.move< bool > (that.value);
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        value.move< naja::verilog::Attribute > (that.value);
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        value.move< naja::verilog::Concatenation::Expressions > (that.value);
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        value.move< naja::verilog::ConstantExpression > (that.value);
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        value.move< naja::verilog::Expression > (that.value);
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        value.move< naja::verilog::GateType > (that.value);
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
        value.move< naja::verilog::Identifier > (that.value);
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        value.move< naja::verilog::Identifiers > (that.value);
        break;

      case symbol_kind::S_net_type: // net_type
        value.move< naja::verilog::Net::Type > (that.value);
        break;

      case symbol_kind::S_number: // number
        value.move< naja::verilog::Number > (that.value);
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        value.move< naja::verilog::Port > (that.value);
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        value.move< naja::verilog::Port::Direction > (that.value);
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        value.move< naja::verilog::Ports > (that.value);
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        value.move< naja::verilog::Range > (that.value);
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        value.move< naja::verilog::RangeIdentifiers > (that.value);
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        value.move< std::string > (that.value);
        break;

      default:
        break;
    }

    location = that.location;
    // that is emptied.
    that.state = empty_state;
    return *this;
  }
#endif

  template <typename Base>
  void
  VerilogParser::yy_destroy_ (const char* yymsg, basic_symbol<Base>& yysym) const
  {
    if (yymsg)
      YY_SYMBOL_PRINT (yymsg, yysym);
  }

#if YYDEBUG
  template <typename Base>
  void
  VerilogParser::yy_print_ (std::ostream& yyo, const basic_symbol<Base>& yysym) const
  {
    std::ostream& yyoutput = yyo;
    YY_USE (yyoutput);
    if (yysym.empty ())
      yyo << "empty symbol";
    else
      {
        symbol_kind_type yykind = yysym.kind ();
        yyo << (yykind < YYNTOKENS ? "token" : "nterm")
            << ' ' << yysym.name () << " ("
            << yysym.location << ": ";
        YY_USE (yykind);
        yyo << ')';
      }
  }
#endif

  void
  VerilogParser::yypush_ (const char* m, YY_MOVE_REF (stack_symbol_type) sym)
  {
    if (m)
      YY_SYMBOL_PRINT (m, sym);
    yystack_.push (YY_MOVE (sym));
  }

  void
  VerilogParser::yypush_ (const char* m, state_type s, YY_MOVE_REF (symbol_type) sym)
  {
#if 201103L <= YY_CPLUSPLUS
    yypush_ (m, stack_symbol_type (s, std::move (sym)));
#else
    stack_symbol_type ss (s, sym);
    yypush_ (m, ss);
#endif
  }

  void
  VerilogParser::yypop_ (int n) YY_NOEXCEPT
  {
    yystack_.pop (n);
  }

#if YYDEBUG
  std::ostream&
  VerilogParser::debug_stream () const
  {
    return *yycdebug_;
  }

  void
  VerilogParser::set_debug_stream (std::ostream& o)
  {
    yycdebug_ = &o;
  }


  VerilogParser::debug_level_type
  VerilogParser::debug_level () const
  {
    return yydebug_;
  }

  void
  VerilogParser::set_debug_level (debug_level_type l)
  {
    yydebug_ = l;
  }
#endif // YYDEBUG

  VerilogParser::state_type
  VerilogParser::yy_lr_goto_state_ (state_type yystate, int yysym)
  {
    int yyr = yypgoto_[yysym - YYNTOKENS] + yystate;
    if (0 <= yyr && yyr <= yylast_ && yycheck_[yyr] == yystate)
      return yytable_[yyr];
    else
      return yydefgoto_[yysym - YYNTOKENS];
  }

  bool
  VerilogParser::yy_pact_value_is_default_ (int yyvalue) YY_NOEXCEPT
  {
    return yyvalue == yypact_ninf_;
  }

  bool
  VerilogParser::yy_table_value_is_error_ (int yyvalue) YY_NOEXCEPT
  {
    return yyvalue == yytable_ninf_;
  }

  int
  VerilogParser::operator() ()
  {
    return parse ();
  }

  int
  VerilogParser::parse ()
  {
    int yyn;
    /// Length of the RHS of the rule being reduced.
    int yylen = 0;

    // Error handling.
    int yynerrs_ = 0;
    int yyerrstatus_ = 0;

    /// The lookahead symbol.
    symbol_type yyla;

    /// The locations where the error started and ended.
    stack_symbol_type yyerror_range[3];

    /// The return value of parse ().
    int yyresult;

#if YY_EXCEPTIONS
    try
#endif // YY_EXCEPTIONS
      {
    YYCDEBUG << "Starting parse\n";


    /* Initialize the stack.  The initial state will be set in
       yynewstate, since the latter expects the semantical and the
       location values to have been already stored, initialize these
       stacks with a primary value.  */
    yystack_.clear ();
    yypush_ (YY_NULLPTR, 0, YY_MOVE (yyla));

  /*-----------------------------------------------.
  | yynewstate -- push a new symbol on the stack.  |
  `-----------------------------------------------*/
  yynewstate:
    YYCDEBUG << "Entering state " << int (yystack_[0].state) << '\n';
    YY_STACK_PRINT ();

    // Accept?
    if (yystack_[0].state == yyfinal_)
      YYACCEPT;

    goto yybackup;


  /*-----------.
  | yybackup.  |
  `-----------*/
  yybackup:
    // Try to take a decision without lookahead.
    yyn = yypact_[+yystack_[0].state];
    if (yy_pact_value_is_default_ (yyn))
      goto yydefault;

    // Read a lookahead token.
    if (yyla.empty ())
      {
        YYCDEBUG << "Reading a token\n";
#if YY_EXCEPTIONS
        try
#endif // YY_EXCEPTIONS
          {
            yyla.kind_ = yytranslate_ (yylex (&yyla.value, &yyla.location));
          }
#if YY_EXCEPTIONS
        catch (const syntax_error& yyexc)
          {
            YYCDEBUG << "Caught exception: " << yyexc.what() << '\n';
            error (yyexc);
            goto yyerrlab1;
          }
#endif // YY_EXCEPTIONS
      }
    YY_SYMBOL_PRINT ("Next token is", yyla);

    if (yyla.kind () == symbol_kind::S_YYerror)
    {
      // The scanner already issued an error message, process directly
      // to error recovery.  But do not keep the error token as
      // lookahead, it is too special and may lead us to an endless
      // loop in error recovery. */
      yyla.kind_ = symbol_kind::S_YYUNDEF;
      goto yyerrlab1;
    }

    /* If the proper action on seeing token YYLA.TYPE is to reduce or
       to detect an error, take that action.  */
    yyn += yyla.kind ();
    if (yyn < 0 || yylast_ < yyn || yycheck_[yyn] != yyla.kind ())
      {
        goto yydefault;
      }

    // Reduce or error.
    yyn = yytable_[yyn];
    if (yyn <= 0)
      {
        if (yy_table_value_is_error_ (yyn))
          goto yyerrlab;
        yyn = -yyn;
        goto yyreduce;
      }

    // Count tokens shifted since error; after three, turn off error status.
    if (yyerrstatus_)
      --yyerrstatus_;

    // Shift the lookahead token.
    yypush_ ("Shifting", state_type (yyn), YY_MOVE (yyla));
    goto yynewstate;


  /*-----------------------------------------------------------.
  | yydefault -- do the default action for the current state.  |
  `-----------------------------------------------------------*/
  yydefault:
    yyn = yydefact_[+yystack_[0].state];
    if (yyn == 0)
      goto yyerrlab;
    goto yyreduce;


  /*-----------------------------.
  | yyreduce -- do a reduction.  |
  `-----------------------------*/
  yyreduce:
    yylen = yyr2_[yyn];
    {
      stack_symbol_type yylhs;
      yylhs.state = yy_lr_goto_state_ (yystack_[yylen].state, yyr1_[yyn]);
      /* Variants are always initialized to an empty instance of the
         correct type. The default '$$ = $1' action is NOT applied
         when using variants.  */
      switch (yyr1_[yyn])
    {
      case symbol_kind::S_75_signed_opt: // signed.opt
        yylhs.value.emplace< bool > ();
        break;

      case symbol_kind::S_attr_spec: // attr_spec
        yylhs.value.emplace< naja::verilog::Attribute > ();
        break;

      case symbol_kind::S_list_of_expressions: // list_of_expressions
      case symbol_kind::S_concatenation: // concatenation
        yylhs.value.emplace< naja::verilog::Concatenation::Expressions > ();
        break;

      case symbol_kind::S_constant_primary: // constant_primary
      case symbol_kind::S_constant_expression: // constant_expression
      case symbol_kind::S_constant_mintypmax_expression: // constant_mintypmax_expression
      case symbol_kind::S_attr_spec_value: // attr_spec_value
        yylhs.value.emplace< naja::verilog::ConstantExpression > ();
        break;

      case symbol_kind::S_primary: // primary
      case symbol_kind::S_expression: // expression
      case symbol_kind::S_86_expression_opt: // expression.opt
      case symbol_kind::S_mintypmax_expression: // mintypmax_expression
      case symbol_kind::S_100_mintypmax_expression_opt: // mintypmax_expression.opt
        yylhs.value.emplace< naja::verilog::Expression > ();
        break;

      case symbol_kind::S_n_input_gatetype: // n_input_gatetype
      case symbol_kind::S_n_output_gatetype: // n_output_gatetype
        yylhs.value.emplace< naja::verilog::GateType > ();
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
        yylhs.value.emplace< naja::verilog::Identifier > ();
        break;

      case symbol_kind::S_hierarchical_parameter_identifier: // hierarchical_parameter_identifier
      case symbol_kind::S_list_of_identifiers: // list_of_identifiers
      case symbol_kind::S_hierarchical_identifier: // hierarchical_identifier
        yylhs.value.emplace< naja::verilog::Identifiers > ();
        break;

      case symbol_kind::S_net_type: // net_type
        yylhs.value.emplace< naja::verilog::Net::Type > ();
        break;

      case symbol_kind::S_number: // number
        yylhs.value.emplace< naja::verilog::Number > ();
        break;

      case symbol_kind::S_port_declaration: // port_declaration
        yylhs.value.emplace< naja::verilog::Port > ();
        break;

      case symbol_kind::S_port_type_io: // port_type_io
        yylhs.value.emplace< naja::verilog::Port::Direction > ();
        break;

      case symbol_kind::S_internal_ports_declaration: // internal_ports_declaration
        yylhs.value.emplace< naja::verilog::Ports > ();
        break;

      case symbol_kind::S_range: // range
      case symbol_kind::S_53_range_opt: // range.opt
      case symbol_kind::S_82_constant_range_expression_opt: // constant_range_expression.opt
        yylhs.value.emplace< naja::verilog::Range > ();
        break;

      case symbol_kind::S_net_lvalue: // net_lvalue
      case symbol_kind::S_list_of_net_lvalues: // list_of_net_lvalues
        yylhs.value.emplace< naja::verilog::RangeIdentifiers > ();
        break;

      case symbol_kind::S_IDENTIFIER_TK: // IDENTIFIER_TK
      case symbol_kind::S_ESCAPED_IDENTIFIER_TK: // ESCAPED_IDENTIFIER_TK
      case symbol_kind::S_STRING_TK: // STRING_TK
      case symbol_kind::S_CONSTVAL_TK: // CONSTVAL_TK
      case symbol_kind::S_BASE_TK: // BASE_TK
      case symbol_kind::S_BASED_CONSTVAL_TK: // BASED_CONSTVAL_TK
      case symbol_kind::S_SIGN_TK: // SIGN_TK
      case symbol_kind::S_unary_operator: // unary_operator
        yylhs.value.emplace< std::string > ();
        break;

      default:
        break;
    }


      // Default location.
      {
        stack_type::slice range (yystack_, yylen);
        YYLLOC_DEFAULT (yylhs.location, range, yylen);
        yyerror_range[1].location = yylhs.location;
      }

      // Perform the reduction.
      YY_REDUCE_PRINT (yyn);
#if YY_EXCEPTIONS
      try
#endif // YY_EXCEPTIONS
        {
          switch (yyn)
            {
  case 6: // identifier: IDENTIFIER_TK
#line 209 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                  { yylhs.value.as < naja::verilog::Identifier > () = naja::verilog::Identifier(yystack_[0].value.as < std::string > ()); }
#line 1358 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 7: // identifier: ESCAPED_IDENTIFIER_TK
#line 210 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                          {
    std::string escaped = yystack_[0].value.as < std::string > ().substr(1, yystack_[0].value.as < std::string > ().size()-2);
    yylhs.value.as < naja::verilog::Identifier > () = naja::verilog::Identifier(escaped, true);
  }
#line 1367 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 8: // primary: number
#line 216 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
         {
  yylhs.value.as < naja::verilog::Expression > ().valid_ = true; yylhs.value.as < naja::verilog::Expression > ().value_ = yystack_[0].value.as < naja::verilog::Number > (); }
#line 1374 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 9: // primary: identifier constant_range_expression.opt
#line 219 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                           { 
  yylhs.value.as < naja::verilog::Expression > ().valid_ = true; yylhs.value.as < naja::verilog::Expression > ().value_ = naja::verilog::RangeIdentifier(yystack_[1].value.as < naja::verilog::Identifier > (), yystack_[0].value.as < naja::verilog::Range > ()); }
#line 1381 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 10: // primary: STRING_TK
#line 221 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
            { yylhs.value.as < naja::verilog::Expression > ().valid_ = true; yylhs.value.as < naja::verilog::Expression > ().value_ = yystack_[0].value.as < std::string > ().substr(1, yystack_[0].value.as < std::string > ().size()-2); }
#line 1387 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 11: // primary: concatenation
#line 222 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                { yylhs.value.as < naja::verilog::Expression > ().valid_ = true; yylhs.value.as < naja::verilog::Expression > ().value_ = std::make_shared<naja::verilog::Concatenation>(yystack_[0].value.as < naja::verilog::Concatenation::Expressions > ()); }
#line 1393 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 12: // constant_primary: number
#line 226 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
         {
  yylhs.value.as < naja::verilog::ConstantExpression > ().valid_ = true; yylhs.value.as < naja::verilog::ConstantExpression > ().value_ = yystack_[0].value.as < naja::verilog::Number > (); }
#line 1400 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 13: // constant_primary: STRING_TK
#line 228 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
            { yylhs.value.as < naja::verilog::ConstantExpression > ().valid_ = true; yylhs.value.as < naja::verilog::ConstantExpression > ().value_ = yystack_[0].value.as < std::string > ().substr(1, yystack_[0].value.as < std::string > ().size()-2); }
#line 1406 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 14: // unary_operator: SIGN_TK
#line 231 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                { yylhs.value.as < std::string > () = yystack_[0].value.as < std::string > (); }
#line 1412 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 15: // constant_expression: constant_primary
#line 233 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                      { 
  yylhs.value.as < naja::verilog::ConstantExpression > () = yystack_[0].value.as < naja::verilog::ConstantExpression > ();
}
#line 1420 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 16: // constant_expression: unary_operator constant_primary
#line 236 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                  {
  auto expression = yystack_[0].value.as < naja::verilog::ConstantExpression > ();
  if (expression.value_.index() == naja::verilog::ConstantExpression::NUMBER) {
    auto number = std::get<naja::verilog::Number>(expression.value_);
    if (yystack_[1].value.as < std::string > () == "-") { number.sign_ = false; }
    yylhs.value.as < naja::verilog::ConstantExpression > ().valid_ = true;
    yylhs.value.as < naja::verilog::ConstantExpression > ().value_ = number;
  } else {
    throw VerilogException("Only constant number expression are supported"); //LCOV_EXCL_LINE
  }
}
#line 1436 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 17: // range: '[' constant_expression ':' constant_expression ']'
#line 248 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                           {
  if (yystack_[3].value.as < naja::verilog::ConstantExpression > ().value_.index() == naja::verilog::ConstantExpression::NUMBER and
      yystack_[1].value.as < naja::verilog::ConstantExpression > ().value_.index() == naja::verilog::ConstantExpression::NUMBER) {
    auto number1 = std::get<naja::verilog::Number>(yystack_[3].value.as < naja::verilog::ConstantExpression > ().value_);
    auto number2 = std::get<naja::verilog::Number>(yystack_[1].value.as < naja::verilog::ConstantExpression > ().value_);
    yylhs.value.as < naja::verilog::Range > () = Range(number1.getInt(), number2.getInt());
  } else {
    throw VerilogException("Only constant number expression are supported"); //LCOV_EXCL_LINE
  }
}
#line 1451 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 18: // range.opt: %empty
#line 259 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                  { yylhs.value.as < naja::verilog::Range > ().valid_ = false; }
#line 1457 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 19: // range.opt: range
#line 259 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                 { yylhs.value.as < naja::verilog::Range > () = yystack_[0].value.as < naja::verilog::Range > (); }
#line 1463 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 20: // port_declaration: list_of_attribute_instance.opt port_type_io range.opt identifier
#line 261 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                                   {
  yylhs.value.as < naja::verilog::Port > () = Port(yystack_[0].value.as < naja::verilog::Identifier > (), yystack_[2].value.as < naja::verilog::Port::Direction > (), yystack_[1].value.as < naja::verilog::Range > ());
  constructor->setCurrentSourceRange(yystack_[2].location.begin.line, yystack_[2].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
}
#line 1472 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 21: // internal_ports_declaration: list_of_attribute_instance.opt port_type_io range.opt list_of_identifiers
#line 266 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                                                      {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yystack_[2].location.begin.line, yystack_[2].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
  for (auto portIdentifier: yystack_[0].value.as < naja::verilog::Identifiers > ()) {
    constructor->internalModuleImplementationPort(Port(portIdentifier, yystack_[2].value.as < naja::verilog::Port::Direction > (), yystack_[1].value.as < naja::verilog::Range > ()));
  }
}
#line 1484 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 22: // port_type_io: INOUT_KW
#line 275 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
              { yylhs.value.as < naja::verilog::Port::Direction > () = naja::verilog::Port::Direction::InOut; }
#line 1490 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 23: // port_type_io: INPUT_KW
#line 276 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
              { yylhs.value.as < naja::verilog::Port::Direction > () = naja::verilog::Port::Direction::Input; }
#line 1496 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 24: // port_type_io: OUTPUT_KW
#line 277 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
              { yylhs.value.as < naja::verilog::Port::Direction > () = naja::verilog::Port::Direction::Output; }
#line 1502 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 26: // hierarchical_parameter_identifier: hierarchical_identifier
#line 282 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                   { yylhs.value.as < naja::verilog::Identifiers > () = yystack_[0].value.as < naja::verilog::Identifiers > (); }
#line 1508 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 27: // constant_mintypmax_expression: constant_expression
#line 284 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                               { yylhs.value.as < naja::verilog::ConstantExpression > () = yystack_[0].value.as < naja::verilog::ConstantExpression > (); }
#line 1514 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 28: // defparam_assignment: hierarchical_parameter_identifier '=' constant_mintypmax_expression
#line 286 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                                         {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addDefParameterAssignment(yystack_[2].value.as < naja::verilog::Identifiers > (), yystack_[0].value.as < naja::verilog::ConstantExpression > ());
}
#line 1524 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 32: // hierarchical_net_identifier: identifier
#line 296 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                             { yylhs.value.as < naja::verilog::Identifier > () = yystack_[0].value.as < naja::verilog::Identifier > (); }
#line 1530 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 33: // net_lvalue: hierarchical_net_identifier constant_range_expression.opt
#line 298 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                      {
  yylhs.value.as < naja::verilog::RangeIdentifiers > () = { naja::verilog::RangeIdentifier(yystack_[1].value.as < naja::verilog::Identifier > (), yystack_[0].value.as < naja::verilog::Range > ()) };
}
#line 1538 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 34: // net_lvalue: '{' list_of_net_lvalues '}'
#line 301 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                              {
  yylhs.value.as < naja::verilog::RangeIdentifiers > () = yystack_[1].value.as < naja::verilog::RangeIdentifiers > ();
}
#line 1546 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 35: // list_of_net_lvalues: hierarchical_net_identifier constant_range_expression.opt
#line 306 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                               {
  yylhs.value.as < naja::verilog::RangeIdentifiers > () = { naja::verilog::RangeIdentifier(yystack_[1].value.as < naja::verilog::Identifier > (), yystack_[0].value.as < naja::verilog::Range > ()) };
}
#line 1554 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 36: // list_of_net_lvalues: list_of_net_lvalues ',' hierarchical_net_identifier constant_range_expression.opt
#line 309 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                                    {
  yystack_[3].value.as < naja::verilog::RangeIdentifiers > ().push_back(naja::verilog::RangeIdentifier(yystack_[1].value.as < naja::verilog::Identifier > (), yystack_[0].value.as < naja::verilog::Range > ()));
  yylhs.value.as < naja::verilog::RangeIdentifiers > () = std::move(yystack_[3].value.as < naja::verilog::RangeIdentifiers > ());
}
#line 1563 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 37: // net_assignment: net_lvalue '=' expression
#line 314 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                          {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addAssign(yystack_[2].value.as < naja::verilog::RangeIdentifiers > (), yystack_[0].value.as < naja::verilog::Expression > ());
}
#line 1573 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 51: // parameter_declaration_assignment: parameter_identifier '=' constant_mintypmax_expression
#line 341 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                                         {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addParameterDeclaration(yystack_[2].value.as < naja::verilog::Identifier > (), yystack_[0].value.as < naja::verilog::ConstantExpression > ());
}
#line 1583 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 52: // net_declaration: net_type signed.opt range.opt list_of_identifiers ';'
#line 347 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                       {
  for (auto netIdentifier: yystack_[1].value.as < naja::verilog::Identifiers > ()) {
    constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
    constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
    constructor->addNet(Net(netIdentifier, yystack_[2].value.as < naja::verilog::Range > (), yystack_[4].value.as < naja::verilog::Net::Type > (), yystack_[3].value.as < bool > ()));
  }
}
#line 1595 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 53: // signed.opt: %empty
#line 356 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
           { yylhs.value.as < bool > () = false; }
#line 1601 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 54: // signed.opt: SIGNED_KW
#line 357 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
            { yylhs.value.as < bool > () = true; }
#line 1607 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 55: // list_of_identifiers: net_identifier
#line 361 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                 {
  yylhs.value.as < naja::verilog::Identifiers > () = { yystack_[0].value.as < naja::verilog::Identifier > () };
}
#line 1615 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 56: // list_of_identifiers: list_of_identifiers ',' net_identifier
#line 364 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                         {
  yystack_[2].value.as < naja::verilog::Identifiers > ().push_back(yystack_[0].value.as < naja::verilog::Identifier > ());
  yylhs.value.as < naja::verilog::Identifiers > () = std::move(yystack_[2].value.as < naja::verilog::Identifiers > ());
}
#line 1624 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 57: // net_identifier: identifier
#line 369 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                           { yylhs.value.as < naja::verilog::Identifier > () = naja::verilog::Identifier(yystack_[0].value.as < naja::verilog::Identifier > ()); }
#line 1630 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 58: // net_type: SUPPLY0_KW
#line 372 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
             { yylhs.value.as < naja::verilog::Net::Type > () = naja::verilog::Net::Type::Supply0; }
#line 1636 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 59: // net_type: SUPPLY1_KW
#line 373 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
             { yylhs.value.as < naja::verilog::Net::Type > () = naja::verilog::Net::Type::Supply1; }
#line 1642 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 60: // net_type: WIRE_KW
#line 374 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
             { yylhs.value.as < naja::verilog::Net::Type > () = naja::verilog::Net::Type::Wire; }
#line 1648 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 63: // number: BASE_TK BASED_CONSTVAL_TK
#line 383 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                            {
  yylhs.value.as < naja::verilog::Number > () = generateNumber(false, "", yystack_[1].value.as < std::string > (), yystack_[0].value.as < std::string > (), yylhs.location.begin.line, yylhs.location.end.line, yylhs.location.begin.column, yylhs.location.end.column);
}
#line 1656 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 64: // number: CONSTVAL_TK BASE_TK BASED_CONSTVAL_TK
#line 386 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                        {
  yylhs.value.as < naja::verilog::Number > () = generateNumber(true, yystack_[2].value.as < std::string > (), yystack_[1].value.as < std::string > (), yystack_[0].value.as < std::string > (), yylhs.location.begin.line, yylhs.location.end.line, yylhs.location.begin.column, yylhs.location.end.column);
}
#line 1664 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 65: // number: CONSTVAL_TK
#line 389 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
              {
  yylhs.value.as < naja::verilog::Number > () = Number(yystack_[0].value.as < std::string > ());
}
#line 1672 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 66: // hierarchical_identifier: identifier
#line 396 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
             {
  yylhs.value.as < naja::verilog::Identifiers > () = { yystack_[0].value.as < naja::verilog::Identifier > () };
}
#line 1680 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 67: // hierarchical_identifier: hierarchical_identifier '.' identifier
#line 399 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                         {
  yystack_[2].value.as < naja::verilog::Identifiers > ().push_back(yystack_[0].value.as < naja::verilog::Identifier > ());
  yylhs.value.as < naja::verilog::Identifiers > () = std::move(yystack_[2].value.as < naja::verilog::Identifiers > ());
}
#line 1689 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 68: // constant_range_expression.opt: %empty
#line 405 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                      { yylhs.value.as < naja::verilog::Range > ().valid_ = false; }
#line 1695 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 69: // constant_range_expression.opt: '[' constant_expression ']'
#line 406 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                              {
  if (yystack_[1].value.as < naja::verilog::ConstantExpression > ().value_.index() == naja::verilog::ConstantExpression::NUMBER) {
    auto number = std::get<naja::verilog::Number>(yystack_[1].value.as < naja::verilog::ConstantExpression > ().value_);
    yylhs.value.as < naja::verilog::Range > () = Range(number.getInt());
  } else {
    throw VerilogException("Only constant number expression are supported"); //LCOV_EXCL_LINE
  }
}
#line 1708 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 70: // constant_range_expression.opt: range
#line 414 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
        {
  yylhs.value.as < naja::verilog::Range > () = yystack_[0].value.as < naja::verilog::Range > ();
}
#line 1716 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 71: // list_of_expressions: expression
#line 419 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
           {
  yylhs.value.as < naja::verilog::Concatenation::Expressions > () = { yystack_[0].value.as < naja::verilog::Expression > () };
}
#line 1724 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 72: // list_of_expressions: list_of_expressions ',' expression
#line 422 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                     {
  yystack_[2].value.as < naja::verilog::Concatenation::Expressions > ().push_back(yystack_[0].value.as < naja::verilog::Expression > ());
  yylhs.value.as < naja::verilog::Concatenation::Expressions > () = std::move(yystack_[2].value.as < naja::verilog::Concatenation::Expressions > ());
}
#line 1733 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 73: // concatenation: '{' list_of_expressions '}'
#line 427 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                           { yylhs.value.as < naja::verilog::Concatenation::Expressions > () = yystack_[1].value.as < naja::verilog::Concatenation::Expressions > (); }
#line 1739 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 74: // expression: primary
#line 429 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                    { yylhs.value.as < naja::verilog::Expression > () = yystack_[0].value.as < naja::verilog::Expression > (); }
#line 1745 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 75: // expression.opt: %empty
#line 431 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                       { yylhs.value.as < naja::verilog::Expression > ().valid_ = false; }
#line 1751 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 76: // expression.opt: expression
#line 431 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                           { yylhs.value.as < naja::verilog::Expression > () = yystack_[0].value.as < naja::verilog::Expression > (); }
#line 1757 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 77: // ordered_port_connection: expression
#line 433 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                    {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addOrderedInstanceConnection(portIndex++, yystack_[0].value.as < naja::verilog::Expression > ());
}
#line 1767 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 80: // port_identifier: identifier
#line 444 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                 { yylhs.value.as < naja::verilog::Identifier > () = yystack_[0].value.as < naja::verilog::Identifier > (); }
#line 1773 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 81: // named_port_connection: '.' port_identifier '(' expression.opt ')'
#line 446 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                  {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addInstanceConnection(yystack_[3].value.as < naja::verilog::Identifier > (), yystack_[1].value.as < naja::verilog::Expression > ());
}
#line 1783 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 84: // $@1: %empty
#line 455 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
  { portIndex = 0; }
#line 1789 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 89: // name_of_module_instance: identifier
#line 461 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                         { yylhs.value.as < naja::verilog::Identifier > () = yystack_[0].value.as < naja::verilog::Identifier > (); }
#line 1795 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 90: // $@2: %empty
#line 463 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                         {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yystack_[0].location.begin.line, yystack_[0].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
  constructor->addInstance(std::move(yystack_[0].value.as < naja::verilog::Identifier > ()));
}
#line 1805 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 91: // module_instance: name_of_module_instance $@2 '(' list_of_port_connections.opt ')'
#line 463 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                 { yylhs.value.as < naja::verilog::Identifier > () = yystack_[4].value.as < naja::verilog::Identifier > (); }
#line 1811 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 92: // parameter_identifier: identifier
#line 469 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                      { yylhs.value.as < naja::verilog::Identifier > () = yystack_[0].value.as < naja::verilog::Identifier > (); }
#line 1817 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 93: // mintypmax_expression: expression
#line 471 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                      { yylhs.value.as < naja::verilog::Expression > () = yystack_[0].value.as < naja::verilog::Expression > (); }
#line 1823 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 94: // mintypmax_expression.opt: %empty
#line 473 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                 { yylhs.value.as < naja::verilog::Expression > ().valid_ = false; }
#line 1829 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 95: // mintypmax_expression.opt: mintypmax_expression
#line 473 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                               { yylhs.value.as < naja::verilog::Expression > () = yystack_[0].value.as < naja::verilog::Expression > (); }
#line 1835 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 96: // named_parameter_assignment: '.' parameter_identifier '(' mintypmax_expression.opt ')'
#line 475 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                                      {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addParameterAssignment(yystack_[3].value.as < naja::verilog::Identifier > (), yystack_[1].value.as < naja::verilog::Expression > ());
}
#line 1845 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 102: // $@3: %empty
#line 491 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                        {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->startInstantiation(std::move(yystack_[0].value.as < naja::verilog::Identifier > ()));
}
#line 1855 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 103: // module_instantiation: module_identifier $@3 parameter_value_assignment list_of_module_instances ';'
#line 495 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                          {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->endInstantiation();
}
#line 1865 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 104: // module_identifier: identifier
#line 501 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                   { yylhs.value.as < naja::verilog::Identifier > () = yystack_[0].value.as < naja::verilog::Identifier > (); }
#line 1871 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 105: // port: identifier
#line 503 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                 {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->internalModuleInterfaceSimplePort(yystack_[0].value.as < naja::verilog::Identifier > ());
}
#line 1881 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 112: // module_arg: port_declaration
#line 517 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                   {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->internalModuleInterfaceCompletePort(yystack_[0].value.as < naja::verilog::Port > ());
}
#line 1890 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 119: // $@4: %empty
#line 527 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                   {
}
#line 1897 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 120: // $@5: %empty
#line 528 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                              {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yystack_[1].location.begin.line, yystack_[1].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
  constructor->internalStartModule(std::move(yystack_[0].value.as < naja::verilog::Identifier > ()));
}
#line 1907 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 121: // module_declaration: list_of_attribute_instance.opt $@4 MODULE_KW module_identifier $@5 list_of_module_args.opt ';' list_of_module_items.opt ENDMODULE_KW
#line 532 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                    {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->internalEndModule();
}
#line 1917 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 122: // attr_spec_value: %empty
#line 539 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                        {
  yylhs.value.as < naja::verilog::ConstantExpression > ().valid_ = false;
}
#line 1925 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 123: // attr_spec_value: '=' constant_expression
#line 542 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                          {
  yylhs.value.as < naja::verilog::ConstantExpression > () = yystack_[0].value.as < naja::verilog::ConstantExpression > ();
}
#line 1933 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 124: // attr_spec: identifier attr_spec_value
#line 546 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                      {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addAttribute(yystack_[1].value.as < naja::verilog::Identifier > (), yystack_[0].value.as < naja::verilog::ConstantExpression > ());
}
#line 1943 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 132: // name_of_gate_instance.opt: %empty
#line 561 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                  { yylhs.value.as < naja::verilog::Identifier > () = naja::verilog::Identifier(); }
#line 1949 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 133: // name_of_gate_instance.opt: identifier
#line 561 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                                                     { yylhs.value.as < naja::verilog::Identifier > () = yystack_[0].value.as < naja::verilog::Identifier > (); }
#line 1955 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 134: // input_terminal: expression
#line 563 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                           {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addGateInputInstanceConnection(portIndex++, yystack_[0].value.as < naja::verilog::Expression > ());
}
#line 1965 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 135: // output_terminal: net_lvalue
#line 569 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                            {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->addGateOutputInstanceConnection(portIndex++, yystack_[0].value.as < naja::verilog::RangeIdentifiers > ());
}
#line 1975 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 138: // $@6: %empty
#line 579 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                 {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yystack_[0].location.begin.line, yystack_[0].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
  constructor->addGateInstance(std::move(yystack_[0].value.as < naja::verilog::Identifier > ()));
  portIndex = 0;
}
#line 1986 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 140: // $@7: %empty
#line 586 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                                  {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yystack_[0].location.begin.line, yystack_[0].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
  constructor->addGateInstance(std::move(yystack_[0].value.as < naja::verilog::Identifier > ()));
  portIndex = 0;
}
#line 1997 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 146: // n_input_gatetype: AND_KW
#line 601 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::And; }
#line 2003 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 147: // n_input_gatetype: NAND_KW
#line 602 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::Nand; }
#line 2009 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 148: // n_input_gatetype: OR_KW
#line 603 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::Or; }
#line 2015 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 149: // n_input_gatetype: NOR_KW
#line 604 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::Nor; }
#line 2021 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 150: // n_input_gatetype: XOR_KW
#line 605 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::Xor; }
#line 2027 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 151: // n_input_gatetype: XNOR_KW
#line 606 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::Xnor; }
#line 2033 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 152: // n_output_gatetype: BUF_KW
#line 609 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::Buf; }
#line 2039 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 153: // n_output_gatetype: NOT_KW
#line 610 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
          { yylhs.value.as < naja::verilog::GateType > () = naja::verilog::GateType::Not; }
#line 2045 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 154: // $@8: %empty
#line 614 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                   {
    constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
    constructor->setCurrentSourceRange(yystack_[0].location.begin.line, yystack_[0].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
    constructor->startGateInstantiation(yystack_[0].value.as < naja::verilog::GateType > ());
  }
#line 2055 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 155: // $@9: %empty
#line 618 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                   {
    constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
    constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
    constructor->endGateInstantiation();
  }
#line 2065 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 157: // $@10: %empty
#line 624 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                    {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yystack_[0].location.begin.line, yystack_[0].location.begin.column, yystack_[0].location.end.line, yystack_[0].location.end.column);
  constructor->startGateInstantiation(yystack_[0].value.as < naja::verilog::GateType > ());
}
#line 2075 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;

  case 158: // $@11: %empty
#line 628 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
                                  {
  constructor->setCurrentLocation(yylhs.location.begin.line, yylhs.location.begin.column);
  constructor->setCurrentSourceRange(yylhs.location.begin.line, yylhs.location.begin.column, yylhs.location.end.line, yylhs.location.end.column);
  constructor->endGateInstantiation();
}
#line 2085 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"
    break;


#line 2089 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"

            default:
              break;
            }
        }
#if YY_EXCEPTIONS
      catch (const syntax_error& yyexc)
        {
          YYCDEBUG << "Caught exception: " << yyexc.what() << '\n';
          error (yyexc);
          YYERROR;
        }
#endif // YY_EXCEPTIONS
      YY_SYMBOL_PRINT ("-> $$ =", yylhs);
      yypop_ (yylen);
      yylen = 0;

      // Shift the result of the reduction.
      yypush_ (YY_NULLPTR, YY_MOVE (yylhs));
    }
    goto yynewstate;


  /*--------------------------------------.
  | yyerrlab -- here on detecting error.  |
  `--------------------------------------*/
  yyerrlab:
    // If not already recovering from an error, report this error.
    if (!yyerrstatus_)
      {
        ++yynerrs_;
        context yyctx (*this, yyla);
        std::string msg = yysyntax_error_ (yyctx);
        error (yyla.location, YY_MOVE (msg));
      }


    yyerror_range[1].location = yyla.location;
    if (yyerrstatus_ == 3)
      {
        /* If just tried and failed to reuse lookahead token after an
           error, discard it.  */

        // Return failure if at end of input.
        if (yyla.kind () == symbol_kind::S_YYEOF)
          YYABORT;
        else if (!yyla.empty ())
          {
            yy_destroy_ ("Error: discarding", yyla);
            yyla.clear ();
          }
      }

    // Else will try to reuse lookahead token after shifting the error token.
    goto yyerrlab1;


  /*---------------------------------------------------.
  | yyerrorlab -- error raised explicitly by YYERROR.  |
  `---------------------------------------------------*/
  yyerrorlab:
    /* Pacify compilers when the user code never invokes YYERROR and
       the label yyerrorlab therefore never appears in user code.  */
    if (false)
      YYERROR;

    /* Do not reclaim the symbols of the rule whose action triggered
       this YYERROR.  */
    yypop_ (yylen);
    yylen = 0;
    YY_STACK_PRINT ();
    goto yyerrlab1;


  /*-------------------------------------------------------------.
  | yyerrlab1 -- common code for both syntax error and YYERROR.  |
  `-------------------------------------------------------------*/
  yyerrlab1:
    yyerrstatus_ = 3;   // Each real token shifted decrements this.
    // Pop stack until we find a state that shifts the error token.
    for (;;)
      {
        yyn = yypact_[+yystack_[0].state];
        if (!yy_pact_value_is_default_ (yyn))
          {
            yyn += symbol_kind::S_YYerror;
            if (0 <= yyn && yyn <= yylast_
                && yycheck_[yyn] == symbol_kind::S_YYerror)
              {
                yyn = yytable_[yyn];
                if (0 < yyn)
                  break;
              }
          }

        // Pop the current state because it cannot handle the error token.
        if (yystack_.size () == 1)
          YYABORT;

        yyerror_range[1].location = yystack_[0].location;
        yy_destroy_ ("Error: popping", yystack_[0]);
        yypop_ ();
        YY_STACK_PRINT ();
      }
    {
      stack_symbol_type error_token;

      yyerror_range[2].location = yyla.location;
      YYLLOC_DEFAULT (error_token.location, yyerror_range, 2);

      // Shift the error token.
      error_token.state = state_type (yyn);
      yypush_ ("Shifting", YY_MOVE (error_token));
    }
    goto yynewstate;


  /*-------------------------------------.
  | yyacceptlab -- YYACCEPT comes here.  |
  `-------------------------------------*/
  yyacceptlab:
    yyresult = 0;
    goto yyreturn;


  /*-----------------------------------.
  | yyabortlab -- YYABORT comes here.  |
  `-----------------------------------*/
  yyabortlab:
    yyresult = 1;
    goto yyreturn;


  /*-----------------------------------------------------.
  | yyreturn -- parsing is finished, return the result.  |
  `-----------------------------------------------------*/
  yyreturn:
    if (!yyla.empty ())
      yy_destroy_ ("Cleanup: discarding lookahead", yyla);

    /* Do not reclaim the symbols of the rule whose action triggered
       this YYABORT or YYACCEPT.  */
    yypop_ (yylen);
    YY_STACK_PRINT ();
    while (1 < yystack_.size ())
      {
        yy_destroy_ ("Cleanup: popping", yystack_[0]);
        yypop_ ();
      }

    return yyresult;
  }
#if YY_EXCEPTIONS
    catch (...)
      {
        YYCDEBUG << "Exception caught: cleaning lookahead and stack\n";
        // Do not try to display the values of the reclaimed symbols,
        // as their printers might throw an exception.
        if (!yyla.empty ())
          yy_destroy_ (YY_NULLPTR, yyla);

        while (1 < yystack_.size ())
          {
            yy_destroy_ (YY_NULLPTR, yystack_[0]);
            yypop_ ();
          }
        throw;
      }
#endif // YY_EXCEPTIONS
  }

  void
  VerilogParser::error (const syntax_error& yyexc)
  {
    error (yyexc.location, yyexc.what ());
  }

  /* Return YYSTR after stripping away unnecessary quotes and
     backslashes, so that it's suitable for yyerror.  The heuristic is
     that double-quoting is unnecessary unless the string contains an
     apostrophe, a comma, or backslash (other than backslash-backslash).
     YYSTR is taken from yytname.  */
  std::string
  VerilogParser::yytnamerr_ (const char *yystr)
  {
    if (*yystr == '"')
      {
        std::string yyr;
        char const *yyp = yystr;

        for (;;)
          switch (*++yyp)
            {
            case '\'':
            case ',':
              goto do_not_strip_quotes;

            case '\\':
              if (*++yyp != '\\')
                goto do_not_strip_quotes;
              else
                goto append;

            append:
            default:
              yyr += *yyp;
              break;

            case '"':
              return yyr;
            }
      do_not_strip_quotes: ;
      }

    return yystr;
  }

  std::string
  VerilogParser::symbol_name (symbol_kind_type yysymbol)
  {
    return yytnamerr_ (yytname_[yysymbol]);
  }



  // VerilogParser::context.
  VerilogParser::context::context (const VerilogParser& yyparser, const symbol_type& yyla)
    : yyparser_ (yyparser)
    , yyla_ (yyla)
  {}

  int
  VerilogParser::context::expected_tokens (symbol_kind_type yyarg[], int yyargn) const
  {
    // Actual number of expected tokens
    int yycount = 0;

    const int yyn = yypact_[+yyparser_.yystack_[0].state];
    if (!yy_pact_value_is_default_ (yyn))
      {
        /* Start YYX at -YYN if negative to avoid negative indexes in
           YYCHECK.  In other words, skip the first -YYN actions for
           this state because they are default actions.  */
        const int yyxbegin = yyn < 0 ? -yyn : 0;
        // Stay within bounds of both yycheck and yytname.
        const int yychecklim = yylast_ - yyn + 1;
        const int yyxend = yychecklim < YYNTOKENS ? yychecklim : YYNTOKENS;
        for (int yyx = yyxbegin; yyx < yyxend; ++yyx)
          if (yycheck_[yyx + yyn] == yyx && yyx != symbol_kind::S_YYerror
              && !yy_table_value_is_error_ (yytable_[yyx + yyn]))
            {
              if (!yyarg)
                ++yycount;
              else if (yycount == yyargn)
                return 0;
              else
                yyarg[yycount++] = YY_CAST (symbol_kind_type, yyx);
            }
      }

    if (yyarg && yycount == 0 && 0 < yyargn)
      yyarg[0] = symbol_kind::S_YYEMPTY;
    return yycount;
  }






  int
  VerilogParser::yy_syntax_error_arguments_ (const context& yyctx,
                                                 symbol_kind_type yyarg[], int yyargn) const
  {
    /* There are many possibilities here to consider:
       - If this state is a consistent state with a default action, then
         the only way this function was invoked is if the default action
         is an error action.  In that case, don't check for expected
         tokens because there are none.
       - The only way there can be no lookahead present (in yyla) is
         if this state is a consistent state with a default action.
         Thus, detecting the absence of a lookahead is sufficient to
         determine that there is no unexpected or expected token to
         report.  In that case, just report a simple "syntax error".
       - Don't assume there isn't a lookahead just because this state is
         a consistent state with a default action.  There might have
         been a previous inconsistent state, consistent state with a
         non-default action, or user semantic action that manipulated
         yyla.  (However, yyla is currently not documented for users.)
       - Of course, the expected token list depends on states to have
         correct lookahead information, and it depends on the parser not
         to perform extra reductions after fetching a lookahead from the
         scanner and before detecting a syntax error.  Thus, state merging
         (from LALR or IELR) and default reductions corrupt the expected
         token list.  However, the list is correct for canonical LR with
         one exception: it will still contain any token that will not be
         accepted due to an error action in a later state.
    */

    if (!yyctx.lookahead ().empty ())
      {
        if (yyarg)
          yyarg[0] = yyctx.token ();
        int yyn = yyctx.expected_tokens (yyarg ? yyarg + 1 : yyarg, yyargn - 1);
        return yyn + 1;
      }
    return 0;
  }

  // Generate an error message.
  std::string
  VerilogParser::yysyntax_error_ (const context& yyctx) const
  {
    // Its maximum.
    enum { YYARGS_MAX = 5 };
    // Arguments of yyformat.
    symbol_kind_type yyarg[YYARGS_MAX];
    int yycount = yy_syntax_error_arguments_ (yyctx, yyarg, YYARGS_MAX);

    char const* yyformat = YY_NULLPTR;
    switch (yycount)
      {
#define YYCASE_(N, S)                         \
        case N:                               \
          yyformat = S;                       \
        break
      default: // Avoid compiler warnings.
        YYCASE_ (0, YY_("syntax error"));
        YYCASE_ (1, YY_("syntax error, unexpected %s"));
        YYCASE_ (2, YY_("syntax error, unexpected %s, expecting %s"));
        YYCASE_ (3, YY_("syntax error, unexpected %s, expecting %s or %s"));
        YYCASE_ (4, YY_("syntax error, unexpected %s, expecting %s or %s or %s"));
        YYCASE_ (5, YY_("syntax error, unexpected %s, expecting %s or %s or %s or %s"));
#undef YYCASE_
      }

    std::string yyres;
    // Argument number.
    std::ptrdiff_t yyi = 0;
    for (char const* yyp = yyformat; *yyp; ++yyp)
      if (yyp[0] == '%' && yyp[1] == 's' && yyi < yycount)
        {
          yyres += symbol_name (yyarg[yyi++]);
          ++yyp;
        }
      else
        yyres += *yyp;
    return yyres;
  }


  const short VerilogParser::yypact_ninf_ = -208;

  const short VerilogParser::yytable_ninf_ = -131;

  const short
  VerilogParser::yypact_[] =
  {
     -25,   -24,    39,     2,  -208,  -208,  -208,   -25,  -208,    32,
    -208,  -208,  -208,    26,  -208,  -208,    18,  -208,   -21,    32,
      50,  -208,    32,    34,  -208,  -208,  -208,    79,    52,  -208,
    -208,    70,  -208,  -208,  -208,  -208,    69,    88,  -208,  -208,
      -4,    84,  -208,  -208,  -208,  -208,  -208,  -208,     8,    93,
       5,     1,  -208,  -208,  -208,  -208,    94,    91,  -208,  -208,
    -208,     7,   110,   132,  -208,    50,  -208,    32,  -208,  -208,
    -208,  -208,  -208,  -208,    29,    32,    32,  -208,  -208,  -208,
    -208,  -208,  -208,  -208,  -208,    94,  -208,  -208,  -208,  -208,
    -208,   116,  -208,  -208,  -208,  -208,  -208,   100,  -208,    32,
    -208,   103,   101,  -208,    13,  -208,    23,  -208,   102,  -208,
     124,  -208,     3,    98,    32,  -208,    94,   118,    32,    32,
      50,   103,    65,    50,  -208,  -208,    46,  -208,    29,  -208,
      32,    50,    50,  -208,  -208,    32,  -208,   123,  -208,    32,
     122,    32,  -208,  -208,  -208,   125,  -208,  -208,   126,   133,
    -208,  -208,    32,    80,  -208,    46,   103,  -208,  -208,  -208,
    -208,  -208,  -208,  -208,  -208,  -208,  -208,    32,    48,   129,
    -208,    49,  -208,  -208,   131,    32,   130,   134,    32,   137,
    -208,   103,  -208,    86,  -208,  -208,  -208,  -208,    32,  -208,
     135,   128,  -208,    32,   136,    29,  -208,  -208,    29,  -208,
    -208,  -208,  -208,    46,   138,   129,  -208,  -208,    53,  -208,
     139,   141,  -208,    46,  -208,    32,  -208,   143,  -208,    46,
     142,    46,    46,  -208,  -208,   145,  -208,   144,   149,  -208,
    -208,   151,  -208,  -208,  -208,    47,   150,  -208,    46,  -208,
      46,    46,  -208,  -208,  -208,   152,  -208,  -208,  -208
  };

  const unsigned char
  VerilogParser::yydefact_[] =
  {
     130,     0,     0,     2,     3,     5,   128,   131,   119,     0,
       1,     4,   129,     0,     6,     7,   122,   125,     0,     0,
       0,   124,     0,     0,   104,   120,    13,    65,     0,    14,
      15,     0,   123,    12,   126,   127,   116,     0,    63,    16,
     130,     0,    64,   117,   105,   112,   113,   114,     0,     0,
     130,   130,   118,    22,    23,    24,    18,     0,   107,    25,
     108,   130,     0,     0,   115,     0,    19,     0,   106,   109,
     121,    58,    59,    60,     0,     0,     0,   146,   147,   148,
     149,   150,   151,   152,   153,    18,    43,    44,    41,    47,
      46,    53,    42,   102,   154,   157,    45,     0,    20,     0,
      32,    68,     0,    38,     0,    92,     0,    49,     0,    66,
       0,    29,     0,    26,     0,    54,    18,   100,   132,   132,
       0,    68,     0,     0,    70,    33,     0,    40,     0,    48,
       0,     0,     0,    31,    30,     0,    57,    21,    55,     0,
       0,     0,   133,   138,   144,   155,   140,   142,   158,     0,
      35,    34,     0,     0,    10,     0,    68,    74,     8,    11,
      37,    39,    50,    27,    51,    28,    67,     0,     0,     0,
      89,     0,    90,    61,     0,   132,     0,     0,   132,     0,
      17,    68,    69,     0,    71,     9,    56,    52,     0,    97,
      99,     0,   103,     0,     0,     0,   145,   156,     0,   143,
     159,    36,    73,     0,     0,     0,   101,    62,    84,   135,
       0,     0,    72,    94,    98,     0,    82,    86,    88,     0,
       0,     0,     0,    93,    95,     0,    80,     0,     0,    77,
      78,    85,    91,   134,   136,     0,     0,    96,    75,    83,
       0,     0,   139,   141,    76,     0,    79,   137,    81
  };

  const short
  VerilogParser::yypgoto_[] =
  {
    -208,  -208,  -208,   171,    -9,  -208,   160,  -208,   -16,   -53,
     -78,  -208,  -208,   140,  -208,  -208,    61,    82,  -208,  -208,
     -93,  -106,  -208,    67,  -208,  -208,  -208,  -208,  -208,  -208,
      51,  -208,  -208,    57,    30,  -208,  -208,    -3,  -208,  -113,
    -208,  -208,  -125,  -208,   -42,  -208,  -208,   -29,  -208,  -208,
    -208,  -208,  -208,     9,  -208,    12,  -208,  -208,    -1,  -208,
    -208,  -208,  -208,  -208,   146,  -208,   147,  -208,  -208,   154,
    -208,  -208,  -208,  -208,  -208,  -208,   179,  -208,   200,  -208,
     -28,  -117,  -207,    14,  -208,    35,  -208,    33,  -208,  -208,
    -208,  -208,  -208,  -208,  -208,  -208,  -208,  -208
  };

  const unsigned char
  VerilogParser::yydefgoto_[] =
  {
       0,     2,     3,     4,   156,   157,    30,    31,   163,   124,
      67,    45,    57,    56,    58,   110,   164,   111,   112,    86,
     101,   102,   122,   103,   104,    87,    59,    88,    89,   106,
     107,    90,   116,   137,   138,    91,   171,   158,   113,   125,
     183,   159,   233,   245,   230,   231,   227,   216,   217,   218,
     219,   220,   172,   173,   194,   108,   224,   225,   189,   190,
     191,   141,    92,   117,    25,    46,    60,    61,    62,    47,
      48,    41,     5,    13,    36,    21,    17,    18,     6,     7,
       8,   143,   234,   210,   235,   144,   174,   147,   177,   148,
     145,    94,    95,    96,   118,   176,   119,   179
  };

  const short
  VerilogParser::yytable_[] =
  {
      16,   160,   146,    66,    32,  -130,   121,   114,   150,  -110,
      24,  -111,    49,    16,     1,   236,    22,    33,     9,    14,
      15,    23,    63,    49,    14,    15,    14,    15,    33,    19,
     184,    44,    66,    63,   247,     1,    43,   133,   139,    10,
       1,     1,    44,   185,     1,    51,     1,   127,    52,    97,
     128,    20,    14,    15,    24,    14,    15,   129,    98,   181,
     130,   146,    33,    66,    99,   100,   105,   109,   201,    14,
      15,   154,    27,    28,    35,    26,    27,    28,   212,    29,
      38,   155,   187,   192,   241,   167,   193,   242,   223,   209,
     100,   215,   209,   -87,   229,    26,    27,    28,    53,    54,
      55,   151,   152,   109,   149,   136,    37,   153,    40,   142,
     142,   120,   182,   244,    70,   229,    42,    33,    50,   100,
      33,   105,   202,   203,    65,    68,   166,   115,    33,    33,
     136,   120,   170,   123,   126,   131,   135,    53,    54,    55,
      71,    72,    73,   100,    74,    75,    76,    77,    78,    79,
      80,    81,    82,    83,    84,    14,    15,   132,   136,   140,
     167,   169,   175,   178,   197,   180,   142,   188,   206,   142,
     195,   200,   205,   198,    11,   208,   221,   213,   222,   105,
     228,   162,   232,   238,   170,   237,   100,   215,   240,   100,
     243,    39,   248,   165,   134,   161,   168,   186,   246,   239,
     204,    34,   207,    85,   214,    64,   226,    12,    69,    93,
     196,   199,   211
  };

  const unsigned char
  VerilogParser::yycheck_[] =
  {
       9,   126,   119,    56,    20,     3,    99,    85,   121,     4,
      19,     4,    40,    22,    39,   222,    37,    20,    42,    23,
      24,    42,    50,    51,    23,    24,    23,    24,    31,     3,
     155,    40,    85,    61,   241,    39,    40,    34,   116,     0,
      39,    39,    51,   156,    39,    37,    39,    34,    40,    65,
      37,    33,    23,    24,    63,    23,    24,    34,    67,   152,
      37,   178,    65,   116,    35,    74,    75,    76,   181,    23,
      24,    25,    26,    27,    40,    25,    26,    27,   203,    29,
      28,    35,    34,    34,    37,    37,    37,    40,   213,   195,
      99,    38,   198,    40,   219,    25,    26,    27,     5,     6,
       7,    36,    37,   112,   120,   114,    27,   123,    39,   118,
     119,    31,    32,   238,     4,   240,    28,   120,    34,   128,
     123,   130,    36,    37,    30,    34,   135,    11,   131,   132,
     139,    31,   141,    30,    33,    33,    38,     5,     6,     7,
       8,     9,    10,   152,    12,    13,    14,    15,    16,    17,
      18,    19,    20,    21,    22,    23,    24,    33,   167,    41,
      37,    39,    37,    37,    34,    32,   175,    38,    40,   178,
      39,    34,    37,    39,     3,    39,    37,    39,    37,   188,
      37,   130,    40,    39,   193,    40,   195,    38,    37,   198,
      40,    31,    40,   132,   112,   128,   139,   167,   240,   228,
     188,    22,   193,    63,   205,    51,   215,     7,    61,    63,
     175,   178,   198
  };

  const unsigned char
  VerilogParser::yystos_[] =
  {
       0,    39,    44,    45,    46,   115,   121,   122,   123,    42,
       0,    46,   121,   116,    23,    24,    47,   119,   120,     3,
      33,   118,    37,    42,    47,   107,    25,    26,    27,    29,
      49,    50,    51,    80,   119,    40,   117,    27,    28,    49,
      39,   114,    28,    40,    47,    54,   108,   112,   113,   123,
      34,    37,    40,     5,     6,     7,    56,    55,    57,    69,
     109,   110,   111,   123,   112,    30,    52,    53,    34,   109,
       4,     8,     9,    10,    12,    13,    14,    15,    16,    17,
      18,    19,    20,    21,    22,    56,    62,    68,    70,    71,
      74,    78,   105,   107,   134,   135,   136,    51,    47,    35,
      47,    63,    64,    66,    67,    47,    72,    73,    98,    47,
      58,    60,    61,    81,    53,    11,    75,   106,   137,   139,
      31,    63,    65,    30,    52,    82,    33,    34,    37,    34,
      37,    33,    33,    34,    60,    38,    47,    76,    77,    53,
      41,   104,    47,   124,   128,   133,   124,   130,   132,    51,
      82,    36,    37,    51,    25,    35,    47,    48,    80,    84,
      85,    66,    73,    51,    59,    59,    47,    37,    76,    39,
      47,    79,    95,    96,   129,    37,   138,   131,    37,   140,
      32,    63,    32,    83,    85,    82,    77,    34,    38,   101,
     102,   103,    34,    37,    97,    39,   128,    34,    39,   130,
      34,    82,    36,    37,    98,    37,    40,    96,    39,    64,
     126,   126,    85,    39,   101,    38,    90,    91,    92,    93,
      94,    37,    37,    85,    99,   100,    47,    89,    37,    85,
      87,    88,    40,    85,   125,   127,   125,    40,    39,    90,
      37,    37,    40,    40,    85,    86,    87,   125,    40
  };

  const unsigned char
  VerilogParser::yyr1_[] =
  {
       0,    43,    44,    45,    45,    46,    47,    47,    48,    48,
      48,    48,    49,    49,    50,    51,    51,    52,    53,    53,
      54,    55,    56,    56,    56,    57,    58,    59,    60,    61,
      61,    62,    63,    64,    64,    65,    65,    66,    67,    67,
      68,    69,    69,    69,    69,    69,    70,    70,    71,    72,
      72,    73,    74,    75,    75,    76,    76,    77,    78,    78,
      78,    79,    79,    80,    80,    80,    81,    81,    82,    82,
      82,    83,    83,    84,    85,    86,    86,    87,    88,    88,
      89,    90,    91,    91,    93,    92,    92,    94,    94,    95,
      97,    96,    98,    99,   100,   100,   101,   102,   102,   103,
     104,   104,   106,   105,   107,   108,   109,   109,   110,   110,
     111,   111,   112,   112,   113,   113,   114,   114,   114,   116,
     117,   115,   118,   118,   119,   120,   120,   121,   122,   122,
     123,   123,   124,   124,   125,   126,   127,   127,   129,   128,
     131,   130,   132,   132,   133,   133,   134,   134,   134,   134,
     134,   134,   135,   135,   137,   138,   136,   139,   140,   136
  };

  const signed char
  VerilogParser::yyr2_[] =
  {
       0,     2,     1,     1,     2,     1,     1,     1,     1,     2,
       1,     1,     1,     1,     1,     1,     2,     5,     0,     1,
       4,     4,     1,     1,     1,     1,     1,     1,     3,     1,
       2,     3,     1,     2,     3,     2,     4,     3,     1,     3,
       3,     2,     2,     2,     2,     2,     1,     1,     3,     1,
       3,     3,     5,     0,     1,     1,     3,     1,     1,     1,
       1,     1,     3,     2,     3,     1,     1,     3,     0,     3,
       1,     1,     3,     3,     1,     0,     1,     1,     1,     3,
       1,     5,     1,     3,     0,     2,     1,     0,     1,     1,
       0,     5,     1,     1,     0,     1,     5,     1,     3,     1,
       0,     4,     0,     5,     1,     1,     2,     1,     1,     2,
       0,     1,     1,     1,     1,     3,     0,     2,     3,     0,
       0,     9,     0,     2,     2,     1,     3,     5,     1,     2,
       0,     1,     0,     1,     1,     1,     1,     3,     0,     7,
       0,     7,     1,     3,     1,     3,     1,     1,     1,     1,
       1,     1,     1,     1,     0,     0,     5,     0,     0,     5
  };


#if YYDEBUG || 1
  // YYTNAME[SYMBOL-NUM] -- String name of the symbol SYMBOL-NUM.
  // First, the terminals, then, starting at \a YYNTOKENS, nonterminals.
  const char*
  const VerilogParser::yytname_[] =
  {
  "\"end of file\"", "error", "\"invalid token\"", "MODULE_KW",
  "ENDMODULE_KW", "INOUT_KW", "INPUT_KW", "OUTPUT_KW", "SUPPLY0_KW",
  "SUPPLY1_KW", "WIRE_KW", "SIGNED_KW", "ASSIGN_KW", "PARAMETER_KW",
  "DEFPARAM_KW", "AND_KW", "NAND_KW", "OR_KW", "NOR_KW", "XOR_KW",
  "XNOR_KW", "BUF_KW", "NOT_KW", "IDENTIFIER_TK", "ESCAPED_IDENTIFIER_TK",
  "STRING_TK", "CONSTVAL_TK", "BASE_TK", "BASED_CONSTVAL_TK", "SIGN_TK",
  "'['", "':'", "']'", "'='", "';'", "'{'", "'}'", "','", "'.'", "'('",
  "')'", "'#'", "'*'", "$accept", "source_text", "list_of_descriptions",
  "description", "identifier", "primary", "constant_primary",
  "unary_operator", "constant_expression", "range", "range.opt",
  "port_declaration", "internal_ports_declaration", "port_type_io",
  "non_port_module_item", "hierarchical_parameter_identifier",
  "constant_mintypmax_expression", "defparam_assignment",
  "list_of_defparam_assignments", "parameter_override",
  "hierarchical_net_identifier", "net_lvalue", "list_of_net_lvalues",
  "net_assignment", "list_of_net_assignments", "continuous_assign",
  "module_or_generate_item", "module_or_generate_item_declaration",
  "parameter_declaration", "list_of_parameter_declarations",
  "parameter_declaration_assignment", "net_declaration", "signed.opt",
  "list_of_identifiers", "net_identifier", "net_type",
  "list_of_module_instances", "number", "hierarchical_identifier",
  "constant_range_expression.opt", "list_of_expressions", "concatenation",
  "expression", "expression.opt", "ordered_port_connection",
  "list_of_ordered_port_connections", "port_identifier",
  "named_port_connection", "list_of_named_port_connections",
  "list_of_port_connections", "$@1", "list_of_port_connections.opt",
  "name_of_module_instance", "module_instance", "$@2",
  "parameter_identifier", "mintypmax_expression",
  "mintypmax_expression.opt", "named_parameter_assignment",
  "list_of_named_parameter_assignments", "list_of_parameter_assignments",
  "parameter_value_assignment", "module_instantiation", "$@3",
  "module_identifier", "port", "module_item", "list_of_module_items",
  "list_of_module_items.opt", "module_arg", "list_of_module_args",
  "list_of_module_args.opt", "module_declaration", "$@4", "$@5",
  "attr_spec_value", "attr_spec", "list_of_attr_spec",
  "attribute_instance", "list_of_attribute_instance",
  "list_of_attribute_instance.opt", "name_of_gate_instance.opt",
  "input_terminal", "output_terminal", "list_of_input_terminals",
  "n_input_gate_instance", "$@6", "n_output_gate_instance", "$@7",
  "list_of_n_output_gate_instances", "list_of_n_input_gate_instances",
  "n_input_gatetype", "n_output_gatetype", "gate_instantiation", "$@8",
  "$@9", "$@10", "$@11", YY_NULLPTR
  };
#endif


#if YYDEBUG
  const short
  VerilogParser::yyrline_[] =
  {
       0,   202,   202,   204,   204,   206,   209,   210,   216,   219,
     221,   222,   226,   228,   231,   233,   236,   248,   259,   259,
     261,   266,   275,   276,   277,   280,   282,   284,   286,   292,
     292,   294,   296,   298,   301,   306,   309,   314,   320,   320,
     322,   325,   326,   327,   328,   329,   332,   332,   334,   337,
     338,   341,   347,   356,   357,   361,   364,   369,   372,   373,
     374,   378,   379,   383,   386,   389,   396,   399,   405,   406,
     414,   419,   422,   427,   429,   431,   431,   433,   440,   441,
     444,   446,   452,   452,   455,   455,   456,   459,   459,   461,
     463,   463,   469,   471,   473,   473,   475,   482,   483,   486,
     488,   488,   491,   491,   501,   503,   509,   509,   511,   511,
     513,   513,   517,   521,   523,   523,   525,   525,   525,   527,
     528,   527,   539,   542,   546,   552,   552,   555,   557,   557,
     559,   559,   561,   561,   563,   569,   577,   577,   579,   579,
     586,   586,   595,   595,   598,   598,   601,   602,   603,   604,
     605,   606,   609,   610,   614,   618,   614,   624,   628,   624
  };

  void
  VerilogParser::yy_stack_print_ () const
  {
    *yycdebug_ << "Stack now";
    for (stack_type::const_iterator
           i = yystack_.begin (),
           i_end = yystack_.end ();
         i != i_end; ++i)
      *yycdebug_ << ' ' << int (i->state);
    *yycdebug_ << '\n';
  }

  void
  VerilogParser::yy_reduce_print_ (int yyrule) const
  {
    int yylno = yyrline_[yyrule];
    int yynrhs = yyr2_[yyrule];
    // Print the symbols being reduced, and their result.
    *yycdebug_ << "Reducing stack by rule " << yyrule - 1
               << " (line " << yylno << "):\n";
    // The symbols being reduced.
    for (int yyi = 0; yyi < yynrhs; yyi++)
      YY_SYMBOL_PRINT ("   $" << yyi + 1 << " =",
                       yystack_[(yynrhs) - (yyi + 1)]);
  }
#endif // YYDEBUG

  VerilogParser::symbol_kind_type
  VerilogParser::yytranslate_ (int t) YY_NOEXCEPT
  {
    // YYTRANSLATE[TOKEN-NUM] -- Symbol number corresponding to
    // TOKEN-NUM as returned by yylex.
    static
    const signed char
    translate_table[] =
    {
       0,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,    41,     2,     2,     2,     2,
      39,    40,    42,     2,    37,     2,    38,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,    31,    34,
       2,    33,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,    30,     2,    32,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,    35,     2,    36,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     2,     2,     2,     2,
       2,     2,     2,     2,     2,     2,     1,     2,     3,     4,
       5,     6,     7,     8,     9,    10,    11,    12,    13,    14,
      15,    16,    17,    18,    19,    20,    21,    22,    23,    24,
      25,    26,    27,    28,    29
    };
    // Last valid token kind.
    const int code_max = 284;

    if (t <= 0)
      return symbol_kind::S_YYEOF;
    else if (t <= code_max)
      return static_cast <symbol_kind_type> (translate_table[t]);
    else
      return symbol_kind::S_YYUNDEF;
  }

#line 9 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"
} } // naja::verilog
#line 2815 "/home/runner/work/naja/naja/thirdparty/naja-verilog/build/src/VerilogParser.cpp"

#line 635 "/home/runner/work/naja/naja/thirdparty/naja-verilog/src/VerilogParser.yy"


void naja::verilog::VerilogParser::error(
  const location_type& l,
  const std::string& err_message ) {
  std::ostringstream reason;
  reason << "Parser error: " << err_message  << '\n'
            << "  begin at line " << l.begin.line <<  " col " << l.begin.column  << '\n' 
            << "  end   at line " << l.end.line <<  " col " << l.end.column << "\n";
  throw VerilogException(reason.str());
}
