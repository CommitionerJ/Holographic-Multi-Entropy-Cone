// Independent enumeration in nonnegative coordinates augmented by slacks.
// On a new cut, compute the MINIMAL SUPPORTS of its zero slice, not
// an adjacency test on the parents. No floating point arithmetic.
#ifdef NDEBUG
#error Exact enumeration requires enabled assertions
#endif
#include <algorithm>
#include <array>
#include <bitset>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace std;
using I=int64_t;
using J=__int128;
using Mask=bitset<192>;
template<size_t N> using Vec=array<I,N>;
template<class T> void read(T& v){for(auto &x:v) if(!(cin>>x)) throw 1;}
template<class T> void write(const T& v){for(auto x:v) cout<<x<<' ';cout<<'\n';}
J gcd128(J a,J b){while(b){J r=a%b;a=b;b=r;}return a;}
template<size_t N> struct Cone{
    struct Point {Vec<N> v{}; Mask supp;};
    vector<Point> pts;
    int step=0, slack=N;
    Cone():pts(N){
        for(int i=0;i<int(N);++i){
            pts[i].v[i]=1;
            pts[i].supp.set(i);
        }
    }
    bool covers() const{
        Mask seen;
        for(const auto& p:pts) seen|=p.supp;
        for(int i=0;i<int(N);++i) if(!seen.test(i))return false;
        return true;
    }
    void add(const Vec<N>& w,bool eq){
        assert(slack<192);
        for(I x:w)assert(x>=-10000000&&x<=10000000);
        vector<int> up,dn;
        vector<Point> retained,boundary;
        vector<I> val;
        for(const Point &p:pts){
            J s=0;
            for(size_t j=0;j<N;++j)s+=J(p.v[j])*w[j];
            assert(s>=-J(10000000000000000LL)&&s<=J(10000000000000000LL));
            if(s>0){
                up.push_back(val.size());
                if(!eq){retained.push_back(p);retained.back().supp.set(slack);}
            }else if(s<0)dn.push_back(val.size());
            else boundary.push_back(p);
            val.push_back(I(s));
        }
        struct Candidate{Mask m; int a,b;};
        vector<vector<Candidate>> level(step+3);
        for(int a:up)for(int b:dn){
            Mask m=pts[a].supp | pts[b].supp;
            if constexpr(N==21) if(__builtin_popcountll((m & Mask(2097148)).to_ullong())>10)continue;
            size_t z=m.count();
            // A nonnegative kernel with at most step+1 equations has
            // minimal supports of size <= step+2, including its slack coordinates.
            if(z<=size_t(step+2))level[z].push_back({m,a,b});
        }
        for(auto& bucket:level)for(auto &u:bucket){
            if(any_of(boundary.begin(),boundary.end(),[&](const Point& p){return (u.m&p.supp)==p.supp;}))continue;
            Point p; p.supp=u.m;
            J g=0; array<J,N> tmp;
            for(size_t j=0;j<N;++j){
                tmp[j]=J(val[u.a])*pts[u.b].v[j]-J(val[u.b])*pts[u.a].v[j];
                g=gcd128(g,tmp[j]);
            }
            assert(g>0);
            for(size_t j=0;j<N;++j){
                J a=tmp[j]/g;
                assert(a>=0&&a<=1000000000000LL);
                p.v[j]=I(a);
            }
            boundary.push_back(p);
        }
        boundary.insert(boundary.end(),retained.begin(),retained.end());
        pts.swap(boundary);
        ++step;
        if(!eq)++slack;
    }
};

using Full=Vec<51>;
using Set6=Vec<6>;
Full fix[12], bell[10], test[9];
vector<Full> graph;
map<Set6,vector<int>> sections;
set<Full> all;
I one=0,strict=0;
void section(Set6 s){
    auto it=sections.find(s);
    if(it==sections.end()){cerr<<"missing section ";write(s);throw 2;}
    Vec<21> idx={50,13};
    for(int i=0;i<13;++i)idx[i+2]=i;
    copy(s.begin(),s.end(),idx.begin()+15);
    Cone<21> c;
    auto add=[&](const Full& row,bool eq){
        Vec<21> a;
        for(int j=0;j<21;++j)a[j]=row[idx[j]]*(j>=2?-1:1);
        c.add(a,eq);
    };
    for(int i:{0,3,6,2,5,1,4,9,8,7})add(bell[i],true);
    for(int k:it->second)add(graph.at(k),false);
    for(auto& p:c.pts){
        Full x{};
        for(int i=0;i<21;++i)x[idx[i]]=p.v[i]*(i>=2?-1:1);
        if(!x[50]||!x[13]){
            assert(x[50]+x[13]>0);
            ++one; continue;
        }
        ++strict;
        Full best=x;
        for(auto &perm:fix){
            Full y;
            for(int j=0;j<51;++j)y[j]=x[perm[j]];
            best=min(best,y);
        }
        all.insert(best);
    }
    sections.erase(it);
}
void supports(){
    for(auto &a:fix)read(a);
    for(auto &a:bell)read(a);
    for(auto &a:test)read(a);
    int n;cin>>n;graph.resize(n);
    for(auto &g:graph)read(g);
    cin>>n;
    while(n--){
        Set6 s;read(s);
        int t;cin>>t;
        vector<int> cut(t);read(cut);
        if(!sections.emplace(s,std::move(cut)).second)throw 3;
    }
    I counts[3]{},labels[3]{},seen=0;
    string flags(6,'1'); flags+=string(30,'0');
    do{
        seen++;
        Set6 s;int j=0;
        for(int i=0;i<36;++i)if(flags[i]=='1')s[j++]=14+i;
        set<Set6> orb;
        for(auto &p:fix){
            Set6 t;for(int i=0;i<6;++i)t[i]=p[s[i]];
            sort(t.begin(),t.end());
            if(t<s){orb.clear();break;}
            orb.insert(t);
        }
        if(orb.empty())continue;
        Cone<6> c;
        int label=2;
        for(int i:{2,0,1,8,7,6,5,4,3}){
            Set6 row;
            for(int k=0;k<6;++k)row[k]=test[i][s[k]];
            c.add(row,i<3);
            if(!c.covers()){label=i<3?0:1;break;}
        }
        counts[label]++;labels[label]+=orb.size();
        if(label==2)section(s);
    }while(prev_permutation(flags.begin(),flags.end()));
    assert(seen==1947792&&sections.empty()&&labels[0]+labels[1]+labels[2]==seen);
    for(int i=0;i<3;++i)cerr<<counts[i]<<' '<<labels[i]<<' ';
    cerr<<one<<' '<<strict<<' '<<all.size()<<'\n';
    for(auto &h:all)write(h);
}
template<size_t N> void single(){
    int e,t;cin>>e>>t;
    Cone<N> c;
    for(int j=0;j<e+t;++j){Vec<N> a;read(a);c.add(a,j<e);}
    for(auto& p:c.pts)write(p.v);
}
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==2);
    if(string(argv[1])=="sparse")supports();
    else if(string(argv[1])=="triple")single<41>();
    else if(string(argv[1])=="table")single<12>();
    else return 1;
    string extra;
    return (cin>>extra)?4:0;
}
