// Select independent witnesses from an existing finite graph pool. No graph search.
#include <array>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>
using I = std::int64_t;
using Row = std::array<I, 51>;
constexpr I P = 1000003;
I power(I a, I n) { I r=1; for(;n;n>>=1,a=a*a%P) if(n&1)r=r*a%P; return r; }
int main() {
    std::ios::sync_with_stdio(false); std::cin.tie(nullptr);
    int ng, nf;
    if(!(std::cin>>ng>>nf) || ng<1 || nf<1) return 2;
    std::vector<Row> graphs(ng);
    for(auto &g:graphs) for(auto &v:g) if(!(std::cin>>v)||v<0||v>1000000000000LL)return 2;
    for(int f=0;f<nf;++f) {
        std::string id; Row h;
        if(!(std::cin>>id))return 2;
        for(auto &v:h) if(!(std::cin>>v)||v>1000000000000LL||v< -1000000000000LL)return 2;
        std::array<Row,51> basis{}; std::array<bool,51> used{};
        std::vector<int> selected; int outside=-1;
        for(int gi=0;gi<ng;++gi) {
            __int128 dot=0;
            for(int j=0;j<51;++j)dot+=__int128(h[j])*graphs[gi][j];
            if(dot>0 && outside<0)outside=gi;
            if(dot!=0 || selected.size()==50) {
                if(selected.size()==50 && outside>=0)break;
                continue;
            }
            Row row=graphs[gi];for(auto &v:row)v%=P;
            for(int j=0;j<51;++j) {
                if(!row[j])continue;
                if(used[j]) {
                    I scale=row[j];
                    for(int k=j;k<51;++k) { row[k]=(row[k]-scale*basis[j][k])%P; if(row[k]<0)row[k]+=P; }
                } else {
                    I inverse=power(row[j],P-2);
                    for(int k=j;k<51;++k)row[k]=row[k]*inverse%P;
                    used[j]=true;basis[j]=row;selected.push_back(gi);break;
                }
            }
        }
        std::cout<<id<<' '<<selected.size()<<' '<<outside;
        for(int g:selected)std::cout<<' '<<g;
        std::cout<<'\n';
        if((f+1)%500==0)std::cerr<<"Existing-pool basis selection: "<<f+1<<'/'<<nf<<'\n';
    }
    std::string extra;if(std::cin>>extra)return 2;
}
