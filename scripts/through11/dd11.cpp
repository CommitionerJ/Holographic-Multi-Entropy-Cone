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
using Mask=bitset<512>;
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
        assert(slack<512);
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
            if constexpr(N==22) if(__builtin_popcountll((m & Mask((1ULL<<22)-4)).to_ullong())>11)continue;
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

#include <thread>
#include <mutex>
#include <atomic>
#include <chrono>
#include <fstream>
#include <unordered_map>
#include <unordered_set>
using Key=array<int,51>;
using Sect=array<int,7>;
struct Hash{
 size_t operator()(Key const &k)const{
   size_t h=123;for(int i=0;i<51;i++)if(k[i])h=(h*1000003)^(i*239+size_t(k[i]));
   return h;
 }
};
Full fix11[12],bell11[10],test11[9];
vector<Sect> jobs;
template<int K> void generate(){
    long counts[3]{},labels[3]{},seen=0;
    string flags(K,'1');flags+=string(36-K,'0');
    do{
        ++seen;
        Vec<K> s;int j=0;
        for(int i=0;i<36;i++)if(flags[i]=='1')s[j++]=14+i;
        int stabilizer=0;
        for(auto &p:fix11){
            Vec<K> t;
            for(int i=0;i<K;i++)t[i]=p[s[i]];
            sort(t.begin(),t.end());
            if(t<s){stabilizer=0;break;}
            stabilizer+=t==s;
        }
        if(!stabilizer)continue;
        Cone<K> c;
        int label=2;
        for(int i:{2,0,1,8,7,6,5,4,3}){
            Vec<K> row;
            for(int k=0;k<K;k++)row[k]=test11[i][s[k]];
            c.add(row,i<3);
            if(!c.covers()){label=i<3?0:1;break;}
        }
        counts[label]++;labels[label]+=12/stabilizer;
        if(label==2){Sect a{};copy(s.begin(),s.end(),a.begin());jobs.push_back(a);}
    }while(prev_permutation(flags.begin(),flags.end()));
    assert(seen==(K==6?1947792:8347680)&&labels[0]+labels[1]+labels[2]==seen);
    if(K==6)assert(counts[0]==125160&&counts[1]==17780&&counts[2]==22680);
    if(K==7)assert(counts[0]==427731&&counts[1]==97364&&counts[2]==178344);
    cout<<"supports "<<K<<" "<<seen;
    for(int i=0;i<3;++i)cout<<" "<<counts[i]<<":"<<labels[i];
    cout<<endl;
}
int n,sz,ma=0;
vector<Full> gr;
vector<int> data11[51];
mutex lock11;
atomic<int> done(0);
atomic<long> calls(0),raw(0),single(0),added(0);
unordered_set<Key,Hash> output;
Key canon11(const Key &h){
 Key best=h;
 for(auto &p:fix11){
  int j=0;
  while(j<51&&h[p[j]]==best[j])j++;
  if(j<51&&h[p[j]]<best[j])for(;j<51;j++)best[j]=h[p[j]];
 }
 return best;
}
struct Oracle{
 unordered_map<Key,int,Hash> price;
 vector<int> score;
 Oracle():score(sz){}
 int test(Key const &h){
   auto it=price.find(h); if(it!=price.end())return it->second;
   long lim=0;int id[51],d=0;
   for(int j=0;j<50;j++)if(h[j]){lim+=abs(h[j]);id[d++]=j;}
   int res=-1;
   if(lim*ma<2000000000){
    int *s=score.data();
    for(int i=0;i<sz;i+=128){
     fill(s+i,s+i+128,0);
     for(int k=0;k<d;k++){
      int j=id[k];const int *a=data11[j].data();
      for(int u=i;u<i+128;u++)s[u]+=h[j]*a[u];
     }
     int m=0;
     for(int u=i;u<i+128;u++)if(s[u]<m){m=s[u];res=u;}
     if(res>=0)break;
    }
   }else{
     for(int i=0;i<n;i++){
      J v=0;for(int j=0;j<51;j++)v+=J(gr[i][j])*h[j];
      if(v<0){res=i;break;}
     }
   }
   if(price.size()>180000)price.clear();
   price.emplace(h,res);++calls;
   return res;
 }
};
void process(int tid,int nt){
 Oracle oracle;
 unordered_set<Key,Hash> local;
 long nr=0,ns=0,na=0;
 for(int w=tid;w<int(jobs.size());w+=nt){
  const auto& supp=jobs[w];
  int k=supp[6]?7:6;
  Vec<22> idx={50,13};
  for(int i=0;i<13;i++)idx[2+i]=i;
  copy(supp.begin(),supp.end(),idx.begin()+15);
  Cone<22> c;
  if(k==6)c.pts.pop_back();
  auto add=[&](Full const &row,bool eq){
    Vec<22> v{};
    for(int i=0;i<15+k;i++)v[i]=row[idx[i]]*(i<2?1:-1);
    c.add(v,eq);
  };
  auto fullkey=[&](const Vec<22>& v){
    Key x{};
    for(int i=0;i<15+k;i++){assert(v[i]>=0&&v[i]<1000000000);x[idx[i]]=int(i<2?v[i]:-v[i]);}
    return x;
  };
  // Start on separating coordinates: three differences and six star tests.
  for(int i:{2,0,1,8,7,6,5,4,3}){
    Full v{};for(int j=14;j<50;j++)v[j]=-test11[i][j];add(v,i<3);
  }
  // D_AC-D_BC etc. are already imposed.
  for(int i:{0,1,2,3,7,8,9})add(bell11[i],true);
  vector<int> cuts;
  while(true){
   vector<int> bad;
   for(auto &p:c.pts)if(p.v[0]&&p.v[1]){
      int j=oracle.test(fullkey(p.v));
      if(j>=0)bad.push_back(j);
      if(bad.size()>=12)break;
   }
   if(bad.empty())break;
   sort(bad.begin(),bad.end());
   int choice=bad[0],best=0;
   for(size_t i=0,m=0;i<bad.size();i++){
      if(i==0||bad[i]!=bad[i-1])m=0;
      if(int(++m)>best){best=m;choice=bad[i];}
   }
   assert(choice>=0&&choice<n);
   add(gr[choice],false);cuts.push_back(choice);++na;
  }
  if(cuts.size()>90){lock_guard<mutex> lk(lock11);cerr<<"large "<<w<<" steps "<<cuts.size()<<" rays "<<c.pts.size()<<endl;}
  for(auto& p:c.pts){
    if(p.v[0]&&p.v[1]){
      Key h=fullkey(p.v);
      ++nr;local.insert(canon11(h));
    }else{assert(p.v[0]||p.v[1]);++ns;}
  }
  int q=++done;
  if(q%10000==0){lock_guard<mutex> g(lock11);cerr<<"done "<<q<<" / "<<jobs.size()<<" priced "<<calls<<endl;}
 }
 lock_guard<mutex> g(lock11);
 raw+=nr;single+=ns;added+=na;
 output.insert(local.begin(),local.end());
}
int main(int argc,char **argv){
 assert(argc==3);
 ios::sync_with_stdio(false);cin.tie(nullptr);
 for(auto &f:fix11)read(f);for(auto &b:bell11)read(b);for(auto &t:test11)read(t);
 cin>>n;assert(n>0);sz=(n+127)/128*128;
 gr.resize(n);
 for(auto& col:data11)col.resize(sz);
 for(int i=0;i<n;i++){
    read(gr[i]);assert(gr[i][50]==0);
    for(int j=0;j<51;j++){
      assert(abs(gr[i][j])<100000000);ma=max(ma,int(abs(gr[i][j])));
      data11[j][i]=gr[i][j];
    }
 }
 generate<6>();generate<7>();
 int nt=stoi(argv[1]);assert(nt>0&&jobs.size()==201024);
 vector<thread> th;
 for(int i=0;i<nt;i++)th.emplace_back(process,i,nt);for(auto &t:th)t.join();
 assert(done==int(jobs.size()));
 vector<Key> result(output.begin(),output.end());sort(result.begin(),result.end());
 ofstream dst(argv[2]);long freq[12][8]{};
 for(auto &h:result){
  int r=0,k=0;
  for(int j=0;j<51;j++){dst<<h[j]<<(j==50?'\n':' ');r+=h[j]<0;k+=h[j]<0&&j>=14;}
  assert(r<=11&&k<=7);
  ++freq[r][k];
 }
 dst.close();assert(dst.good());
 cout<<"sections "<<done<<" cuts "<<added<<" strict "<<raw<<" one "<<single<<" unique "<<output.size()<<endl;
 for(int i=1;i<=11;i++){cout<<i<<":";for(auto v:freq[i])cout<<" "<<v;cout<<endl;}
}
