struct Date { unsigned char day, month; int year; };
Date d = {.day = 1, .year = 2000, .month = 1};   // valid C99, ill-formed C++20: out of order
int main() {}
