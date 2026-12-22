// Exact modular minors and integer saturation, with no discovery-code dependency.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using I = std::int64_t;
constexpr I P = 1000003;
using Row = std::array<I, 51>;

I power(I x, I n) {
    I result = 1;
    for (; n; n >>= 1, x = x * x % P) if (n & 1) result = result * x % P;
    return result;
}

I determinant(std::array<std::array<I, 50>, 50> a) {
    I result = 1;
    for (int k = 0; k < 50; ++k) {
        int pivot = k;
        while (pivot < 50 && a[pivot][k] == 0) ++pivot;
        if (pivot == 50) return 0;
        if (pivot != k) { std::swap(a[k], a[pivot]); result = P - result; }
        result = result * a[k][k] % P;
        I inverse = power(a[k][k], P - 2);
        for (int r = k + 1; r < 50; ++r) {
            I scale = a[r][k] * inverse % P;
            if (!scale) continue;
            for (int j = k + 1; j < 50; ++j) {
                I value = (a[r][j] - scale * a[k][j]) % P;
                a[r][j] = value < 0 ? value + P : value;
            }
            a[r][k] = 0;
        }
    }
    return result;
}

int main(int argc, char **argv) {
    const bool dual = argc == 2 && std::string(argv[1]) == "--rays";
    if (argc != 1 && !dual) return 2;
    try {
        std::ios::sync_with_stdio(false);
        std::cin.tie(nullptr);
        int graph_count, facet_count;
        if (!(std::cin >> graph_count >> facet_count) || graph_count < 1 || facet_count < 1)
            throw std::runtime_error("invalid header");
        std::vector<Row> graphs(graph_count);
        for (auto &g : graphs) for (auto &x : g)
            if (!(std::cin >> x) || (!dual && x < 0) || x <= -(I(1) << 50) || x >= (I(1) << 50))
                throw std::runtime_error("invalid witness vector");
        for (int f = 0; f < facet_count; ++f) {
            std::string id;
            Row h;
            if (!(std::cin >> id)) throw std::runtime_error("missing facet");
            for (auto &x : h) if (!(std::cin >> x) || (dual && x < 0) || x <= -(I(1) << 50) || x >= (I(1) << 50))
                throw std::runtime_error("invalid normal");
            int deleted = 0;
            while (deleted < 51 && h[deleted] == 0) ++deleted;
            if (deleted == 51) throw std::runtime_error("zero normal");
            std::array<std::array<I, 50>, 50> matrix;
            for (int r = 0; r < 50; ++r) {
                int graph;
                if (!(std::cin >> graph) || graph < 0 || graph >= graph_count) throw std::runtime_error("invalid graph reference");
                __int128 dot = 0;
                int column = 0;
                for (int j = 0; j < 51; ++j) {
                    dot += __int128(h[j]) * graphs[graph][j];
                    if (j != deleted) matrix[r][column++] = (graphs[graph][j] % P + P) % P;
                }
                if (dot != 0) throw std::runtime_error(id + ": saturation failure");
            }
            if (!dual) {
                int outside;
                if (!(std::cin >> outside) || outside < 0 || outside >= graph_count) throw std::runtime_error("invalid outside reference");
                __int128 dot = 0;
                for (int j = 0; j < 51; ++j) dot += __int128(h[j]) * graphs[outside][j];
                if (dot <= 0) throw std::runtime_error(id + ": nonpositive outside slack");
            }
            I residue = determinant(matrix);
            if (!residue) throw std::runtime_error(id + ": minor zero modulo 1000003 (not proof of rank deficiency)");
            std::cout << id << ',' << deleted << ',' << residue << '\n';
            if ((f + 1) % 10000 == 0) std::cerr << "Exact rank checks: " << f + 1 << '\n';
        }
        std::string trailing;
        if (std::cin >> trailing) throw std::runtime_error("unexpected trailing input");
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
