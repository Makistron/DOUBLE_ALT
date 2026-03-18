import sys
import re
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional, Dict, Any


class TokenType(Enum):
    DOUBLE = 'DOUBLE'
    ID = 'ID'
    PLUS = '+'
    MINUS = '-'
    MUL = '*'
    DIV = '/'
    LPAREN = '('
    RPAREN = ')'
    EOF = 'EOF'
    ERROR = 'ERROR'


@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    column: int
    
    def __str__(self):
        return f"Token({self.type.value}, '{self.value}', {self.line}:{self.column})"
    
    def __repr__(self):
        return self.__str__()


class Scanner:
    def __init__(self, input_stream: str):
        self.input = input_stream
        self.pos = 0
        self.line = 1
        self.column = 1
        self.length = len(input_stream)
        
    def _current_char(self) -> Optional[str]:
        if self.pos < self.length:
            return self.input[self.pos]
        return None
    
    def _next_char(self) -> None:
        if self.pos < self.length:
            if self.input[self.pos] == '\n':
                self.line += 1
                self.column = 1
            else:
                self.column += 1
            self.pos += 1
    
    def _skip_whitespace(self) -> None:
        while self._current_char() is not None and self._current_char().isspace():
            self._next_char()
    
    def _read_number(self) -> str:
        start_col = self.column
        number = []
        has_dot = False
        
        while self._current_char() is not None and self._current_char().isdigit():
            number.append(self._current_char())
            self._next_char()
        
        if self._current_char() == '.':
            has_dot = True
            number.append(self._current_char())
            self._next_char()
            
            while self._current_char() is not None and self._current_char().isdigit():
                number.append(self._current_char())
                self._next_char()
        
        if not has_dot and not number:
            raise ValueError(f"Некорректное число в {self.line}:{start_col}")
        
        return ''.join(number)
    
    def _read_identifier(self) -> str:
        ident = []
        while (self._current_char() is not None and 
               self._current_char().isalpha()):
            ident.append(self._current_char())
            self._next_char()
        return ''.join(ident)
    
    def get_next_token(self) -> Token:
        self._skip_whitespace()
        
        if self.pos >= self.length:
            return Token(TokenType.EOF, '', self.line, self.column)
        
        current = self._current_char()
        start_line = self.line
        start_col = self.column
        
        try:
            if current == '+':
                self._next_char()
                return Token(TokenType.PLUS, '+', start_line, start_col)
            elif current == '-':
                self._next_char()
                return Token(TokenType.MINUS, '-', start_line, start_col)
            elif current == '*':
                self._next_char()
                return Token(TokenType.MUL, '*', start_line, start_col)
            elif current == '/':
                self._next_char()
                return Token(TokenType.DIV, '/', start_line, start_col)
            elif current == '(':
                self._next_char()
                return Token(TokenType.LPAREN, '(', start_line, start_col)
            elif current == ')':
                self._next_char()
                return Token(TokenType.RPAREN, ')', start_line, start_col)
            elif current.isdigit() or current == '.':
                if current == '.':
                    next_char = self.input[self.pos + 1] if self.pos + 1 < self.length else None
                    if next_char is None or not next_char.isdigit():
                        raise ValueError(f"Некорректное число: одиночная точка в {self.line}:{self.column}")
                
                number = self._read_number()
                return Token(TokenType.DOUBLE, number, start_line, start_col)
            elif current.isalpha():
                ident = self._read_identifier()
                return Token(TokenType.ID, ident, start_line, start_col)
            else:
                raise ValueError(f"Неизвестный символ '{current}' в {self.line}:{self.column}")
                
        except Exception as e:
            self._next_char()
            return Token(TokenType.ERROR, str(e), start_line, start_col)
    
    def tokenize(self) -> List[Token]:
        tokens = []
        errors = []
        
        while True:
            token = self.get_next_token()
            if token.type == TokenType.ERROR:
                errors.append(token.value)
            elif token.type != TokenType.EOF:
                tokens.append(token)
            
            if token.type == TokenType.EOF:
                break
        
        if errors:
            error_msg = "\n".join(errors)
            raise SyntaxError(f"Лексические ошибки:\n{error_msg}")
        
        return tokens


class Parser:
    class ASTNode:
        pass
    
    @dataclass
    class BinaryOp(ASTNode):
        op: str
        left: 'Parser.ASTNode'
        right: 'Parser.ASTNode'
        line: int
        column: int
        
    @dataclass
    class Number(ASTNode):
        value: float
        line: int
        column: int
        
    @dataclass
    class Variable(ASTNode):
        name: str
        line: int
        column: int
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.current_token: Optional[Token] = None
        self._advance()
        
    def _advance(self) -> None:
        if self.pos < len(self.tokens):
            self.current_token = self.tokens[self.pos]
            self.pos += 1
        else:
            self.current_token = Token(TokenType.EOF, '', -1, -1)
    
    def _peek(self) -> TokenType:
        return self.current_token.type
    
    def _peek_value(self) -> str:
        return self.current_token.value
    
    def _match(self, expected_type: TokenType) -> bool:
        return self._peek() == expected_type
    
    def _consume(self, expected_type: TokenType, error_msg: str) -> Token:
        if self._match(expected_type):
            token = self.current_token
            self._advance()
            return token
        else:
            self._error(f"{error_msg}. Найден '{self._peek_value()}' ({self._peek().value})")
    
    def _error(self, message: str) -> None:
        if self.current_token and self.current_token.line > 0:
            raise SyntaxError(f"Синтаксическая ошибка в {self.current_token.line}:{self.current_token.column}: {message}")
        else:
            raise SyntaxError(f"Синтаксическая ошибка: {message}")
    
    def parse(self) -> ASTNode:
        return self._E()
    
    def _E(self) -> ASTNode:
        node = self._T()
        
        while self._match(TokenType.PLUS) or self._match(TokenType.MINUS):
            op_token = self.current_token
            op = self._peek_value()
            self._advance()
            right = self._T()
            node = self.BinaryOp(op, node, right, op_token.line, op_token.column)
        
        return node
    
    def _T(self) -> ASTNode:
        node = self._F()
        
        while self._match(TokenType.MUL) or self._match(TokenType.DIV):
            op_token = self.current_token
            op = self._peek_value()
            self._advance()
            right = self._F()
            node = self.BinaryOp(op, node, right, op_token.line, op_token.column)
        
        return node
    
    def _F(self) -> ASTNode:
        if self._match(TokenType.DOUBLE):
            token = self.current_token
            value = float(token.value)
            self._advance()
            return self.Number(value, token.line, token.column)
        
        elif self._match(TokenType.ID):
            token = self.current_token
            name = token.value
            self._advance()
            return self.Variable(name, token.line, token.column)
        
        elif self._match(TokenType.LPAREN):
            self._advance()
            node = self._E()
            self._consume(TokenType.RPAREN, "Ожидалась закрывающая скобка ')'")
            return node
        
        else:
            self._error(f"Ожидалось число, переменная или '('")
    
    def evaluate(self, node: ASTNode, variables: Dict[str, float] = None) -> float:
        if variables is None:
            variables = {}
        
        if isinstance(node, self.Number):
            return node.value
        
        elif isinstance(node, self.Variable):
            if node.name not in variables:
                print(f"Предупреждение: переменная '{node.name}' не определена, используется 0")
                return 0.0
            return variables[node.name]
        
        elif isinstance(node, self.BinaryOp):
            left_val = self.evaluate(node.left, variables)
            right_val = self.evaluate(node.right, variables)
            
            if node.op == '+':
                return left_val + right_val
            elif node.op == '-':
                return left_val - right_val
            elif node.op == '*':
                return left_val * right_val
            elif node.op == '/':
                if right_val == 0:
                    raise ZeroDivisionError(f"Деление на ноль в {node.line}:{node.column}")
                return left_val / right_val
            else:
                raise ValueError(f"Неизвестная операция '{node.op}'")
        
        else:
            raise TypeError(f"Неизвестный тип узла AST: {type(node)}")
    
    def print_ast(self, node: ASTNode, indent: str = "") -> None:
        if isinstance(node, self.Number):
            print(f"{indent}Number({node.value})")
        elif isinstance(node, self.Variable):
            print(f"{indent}Variable({node.name})")
        elif isinstance(node, self.BinaryOp):
            print(f"{indent}BinaryOp('{node.op}')")
            self.print_ast(node.left, indent + "  ")
            self.print_ast(node.right, indent + "  ")


def main():
    print("=" * 60)
    print("Транслятор арифметических выражений")
    print("Грамматика: рекурсивный нисходящий предикативный разбор")
    print("Поддерживаемые операции: +, -, *, /, ( )")
    print("Числа: целые и с плавающей точкой (2.0, 10., .5)")
    print("Переменные: последовательности латинских букв")
    print("=" * 60)
    
    source = input("\nВыберите источник ввода (1 - терминал, 2 - файл): ").strip()
    
    input_text = ""
    
    if source == "2":
        filename = input("Введите имя файла: ").strip()
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                input_text = f.read()
            print(f"\nПрочитано из файла '{filename}':")
            print(input_text)
        except Exception as e:
            print(f"Ошибка при чтении файла: {e}")
            return
    else:
        print("\nВведите выражение (Enter для завершения ввода):")
        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)
        input_text = "\n".join(lines)
    
    if not input_text.strip():
        print("Пустой ввод. Завершение работы.")
        return
    
    print("\n" + "=" * 60)
    print("НАЧАЛО ТРАНСЛЯЦИИ")
    print("=" * 60)
    
    try:
        print("\n[1] ЛЕКСИЧЕСКИЙ АНАЛИЗ (сканирование)")
        scanner = Scanner(input_text)
        tokens = scanner.tokenize()
        print(f"Найдено токенов: {len(tokens)}")
        for token in tokens:
            print(f"  {token}")
        
        print("\n[2] СИНТАКСИЧЕСКИЙ АНАЛИЗ (парсинг)")
        parser = Parser(tokens)
        ast = parser.parse()
        print("Разбор успешно завершен")
        print("\nАбстрактное синтаксическое дерево (AST):")
        parser.print_ast(ast)
        
        print("\n[3] СЕМАНТИЧЕСКИЙ АНАЛИЗ (вычисление)")
        
        variables = {}
        variable_nodes = []
        
        def collect_vars(node):
            if isinstance(node, parser.Variable):
                variable_nodes.append(node.name)
            elif isinstance(node, parser.BinaryOp):
                collect_vars(node.left)
                collect_vars(node.right)
        
        collect_vars(ast)
        
        if variable_nodes:
            print(f"Обнаружены переменные: {set(variable_nodes)}")
            for var_name in sorted(set(variable_nodes)):
                try:
                    value_input = input(f"  Введите значение для '{var_name}': ")
                    variables[var_name] = float(value_input)
                except ValueError:
                    print(f"    Некорректное значение, используется 0")
                    variables[var_name] = 0.0
        
        result = parser.evaluate(ast, variables)
        print(f"\nРЕЗУЛЬТАТ ВЫЧИСЛЕНИЯ: {result}")
        
        print("\n" + "=" * 60)
        print("ТРАНСЛЯЦИЯ ЗАВЕРШЕНА УСПЕШНО")
        print("=" * 60)
        
    except SyntaxError as e:
        print(f"\n❌ СИНТАКСИЧЕСКАЯ ОШИБКА: {e}")
    except ZeroDivisionError as e:
        print(f"\n❌ ОШИБКА ВЫЧИСЛЕНИЯ: {e}")
    except Exception as e:
        print(f"\n❌ НЕПРЕДВИДЕННАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()