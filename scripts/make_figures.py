"""Generate print diagrams and exploratory figures directly from the implementation and data."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Polygon, Rectangle, Circle
from src.data_loader import ROOT, load_raw
from src.preprocessing import clean, catalogue

OUT=ROOT/"documentation/figures"


def diagram(file,title,nodes,arrows):
    fig,ax=plt.subplots(figsize=(9,4.25),layout="constrained")
    ax.set(xlim=(0,1),ylim=(0,1))
    ax.axis("off")
    ax.text(.02,.96,title,size=16,weight="bold",color="#272234",va="top")
    for a,b in arrows:
        xa,ya,_,_=nodes[a]
        xb,yb,_,_=nodes[b]
        dx,dy=xb-xa,yb-ya
        reach=min(.133/abs(dx) if dx else 10,.091/abs(dy) if dy else 10)
        ax.annotate("",xy=(xb-dx*reach,yb-dy*reach),xytext=(xa+dx*reach,ya+dy*reach),
                    arrowprops=dict(arrowstyle="-|>",color="#796f7a",lw=1.6))
    for x,y,label,sub in nodes:
        ax.add_patch(FancyBboxPatch((x-.128,y-.085),.256,.17,boxstyle="round,pad=0.006,rounding_size=.016",
                                    fc="#f4eff2",ec="#b9a7b1",lw=1.1))
        ax.text(x,y+.022,label,ha="center",va="center",fontsize=10,weight="bold",color="#372835")
        ax.text(x,y-.038,sub,ha="center",va="center",fontsize=8,color="#594c55")
    fig.savefig(OUT/(file+".png"),dpi=175,bbox_inches="tight",facecolor="white")
    plt.close(fig)


def viewer_cases():
    fig,ax=plt.subplots(figsize=(9,4.0),layout="constrained")
    ax.set(xlim=(0,1),ylim=(0,1),aspect="auto")
    ax.axis("off")
    ax.add_patch(Rectangle((.36,.04),.62,.92,fill=False,ec="#8e818a"))
    ax.text(.39,.90,"CINEVERSE",weight="bold",fontsize=11)
    ax.add_patch(Circle((.12,.62),.035,ec="#594450",fc="white"))
    ax.plot([.12,.12],[.58,.42],color="#594450")
    ax.plot([.06,.18],[.53,.53],color="#594450")
    ax.plot([.06,.12,.18],[.30,.42,.30],color="#594450")
    ax.text(.12,.22,"Local viewer",ha="center",fontsize=11)
    for y,label in zip([.77,.61,.45,.29,.13],["Find and inspect films","Request recommendations","Save or remove favourites",
                                                 "Explore dataset analytics","Read the AI explanation"]):
        ax.plot([.19,.45],[.53,y],color="#91848b",lw=1)
        ax.add_patch(Ellipse((.685,y),.47,.138,fc="#f4eff2",ec="#a8959f"))
        ax.text(.685,y,label,ha="center",va="center",fontsize=11)
    fig.savefig(OUT/"use_cases.png",dpi=180,bbox_inches="tight")
    plt.close(fig)


def ranking_flowchart():
    fig,ax=plt.subplots(figsize=(9,4.7),layout="constrained")
    ax.set(xlim=(0,1),ylim=(0,1))
    ax.axis("off")
    def box(x,y,label):
        ax.add_patch(FancyBboxPatch((x-.143,y-.073),.286,.146,boxstyle="round,pad=.005,rounding_size=.016",fc="#f4eff2",ec="#ac97a3"))
        ax.text(x,y,label,ha="center",va="center",fontsize=10)
    def arrow(x1,y1,x2,y2):
        ax.annotate("",xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle="-|>",color="#715d69",lw=1.4))
    box(.18,.82,"Select seeds and filters")
    box(.50,.82,"Score eligible films")
    ax.add_patch(Polygon([(.8,.94),(.955,.82),(.8,.70),(.645,.82)],fc="#f9efe7",ec="#ac8c74"))
    ax.text(.8,.82,"Any positive CF?",ha="center",va="center",fontsize=10,weight="bold")
    arrow(.33,.82,.35,.82)
    arrow(.64,.82,.66,.82)
    box(.40,.47,"Scale lists and blend")
    box(.80,.47,"Use content alone")
    arrow(.73,.76,.43,.55)
    arrow(.80,.70,.80,.55)
    ax.text(.55,.70,"Yes",fontsize=10)
    ax.text(.82,.62,"No",fontsize=10)
    box(.62,.18,"Order positive scores")
    box(.20,.18,"Display top K and reasons")
    arrow(.40,.39,.58,.26)
    arrow(.80,.39,.66,.26)
    arrow(.47,.18,.35,.18)
    fig.savefig(OUT/"workflow.png",dpi=180,bbox_inches="tight")
    plt.close(fig)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    diagram("architecture","Two catalogues and their recommendation paths",[
        (.16,.72,"MovieLens archive","ratings, genres, tags, links"),(.5,.72,"Verified hybrid","TF-IDF + sparse viewer ratings"),
        (.84,.72,"Film discovery","search, inspect, compare"),
        (.16,.43,"TMDB v3 service","authorized paginated metadata"),(.50,.43,"Cold-start content","hashed text + cosine similarity"),
        (.84,.19,"Collection","namespaced SQLite keys"),(.16,.19,"Offline snapshot","seven-day metadata and art")],
        [(0,1),(1,2),(0,4),(3,4),(4,2),(2,5),(3,6)])
    diagram("data_flow","Data flow",[(.16,.69,"Official archive","four CSV files"),(.5,.69,"Clean tables","validate keys and values"),
          (.84,.69,"Catalogue","features and statistics"),(.84,.31,"Fitted model","sparse matrices"),
          (.5,.31,"Ranking request","seed IDs and filters"),(.16,.31,"Film cards","matches and evidence")],
          [(0,1),(1,2),(2,3),(3,4),(4,5)])
    viewer_cases()
    ranking_flowchart()
    data=clean(load_raw())
    films=catalogue(data)
    fig,axes=plt.subplots(1,2,figsize=(9,3.8),layout="constrained")
    data["ratings"].rating.value_counts().sort_index().plot.bar(ax=axes[0],color="#8a455d",rot=0)
    axes[0].set(xlabel="Rating (stars)",ylabel="Rating events",title="Recorded ratings")
    films.year.dropna().astype(int).value_counts().sort_index().plot(ax=axes[1],color="#614f82")
    axes[1].set(xlabel="Release year",ylabel="Films",title="Catalogue by release year")
    fig.savefig(OUT/"eda.png",dpi=170)
    plt.close(fig)


if __name__=="__main__":
    main()

