package dev.terrasettlements;

import java.util.*;
import static dev.terrasettlements.SettlementPlan.*;
import static dev.terrasettlements.BuildingUse.*;

/** A throwaway ledger for one existing city's infill. Positive evidence at block precision,
 * never merely overlapping renderer bounding boxes. Roof projections, path to each doorway,
 * actual grade shoulders, working land, courtyard gardens and a margin for visible windows stay reserved. */
final class BoroughParcels {
    private static final int E=304,O=E/2;final int x,z;
    final BitSet full=new BitSet(E*E),lived=new BitSet(E*E),ground=new BitSet(E*E);
    BoroughParcels(int x,int z,List<SettlementPiece> houses,List<SettlementPiece> fixtures,List<SettlementPiece> gardens){this.x=x;this.z=z;for(var h:houses)claim(h);for(var f:fixtures)claim(f);for(var g:gardens)claim(g);}
    int ix(int wx,int wz){int u=wx-x+O,v=wz-z+O;return u>=0&&u<E&&v>=0&&v<E?u+v*E:-1;}
    boolean blocked(int wx,int wz){int k=ix(wx,wz);return k<0||full.get(k);}
    boolean groundBlocked(int wx,int wz){int k=ix(wx,wz);return k<0||ground.get(k);}
    boolean lived(int wx,int wz){int k=ix(wx,wz);return k>=0&&lived.get(k);}
    void add(int wx,int wz,boolean housing,boolean below){int i=ix(wx,wz);if(i>=0){full.set(i);if(below)ground.set(i);if(housing)lived.set(i);}}
    void at(SettlementPiece h,int u,int v,boolean house,boolean below){add(h.x+rx(u,v,h.r),h.z+rz(u,v,h.r),house,below);}
    void claim(SettlementPiece h){
        var b=BlueprintCatalog.byId(h.blueprint);if(h.cells!=null){for(int i=0;i+3<h.cells.length;i+=4){int wx=h.cells[i],wz=h.cells[i+2];for(int d=-1;d<=1;d++)for(int e=-1;e<=1;e++)add(wx+d,wz+e,false,true);}return;}
        var box=h.getBoundingBox();
        if(!h.resident||b==null||!b.id.startsWith("v28_")&&!b.id.startsWith("v37_close_")&&!b.id.startsWith("v38_deep_close_")&&!b.id.startsWith("v22_")&&!MerchantFrontages.owns(b.id)){
            for(int wx=box.minX();wx<=box.maxX();wx++)for(int wz=box.minZ();wz<=box.maxZ();wz++)add(wx,wz,h.resident,true);return;
        }
        for(var e:b.columns.entrySet()){long k=e.getKey();at(h,(int)(k>>32),(int)k,true,e.getValue()[0]<=3);}
        for(var f:b.floor_mask)at(h,f[0],f[1],true,true);
        if(h.grade!=null)for(int j=0;j<h.grade.length;j+=4)at(h,h.grade[j],h.grade[j+1],false,true);
        // Front steps are rights of way, not a spare lot. A detached side window deserves daylight.
        for(int v=-3;v<0;v++)for(int u=-1;u<=1;u++){int wx=h.x+rx(u,v,h.r),wz=h.z+rz(u,v,h.r);add(wx,wz,false,false);}
        if(!b.id.contains("_row_")&&!b.id.startsWith("v37_close_")&&!b.id.startsWith("v38_deep_close_"))for(int j=0;j<b.blocks.length;j+=4){int u=b.blocks[j],v=b.blocks[j+2];if(Math.abs(u)!=h.w/2||b.blocks[j+1]<1||!b.palette[b.blocks[j+3]].Name().contains("glass"))continue;at(h,u+Integer.signum(u),v,false,true);}
    }
    boolean fits(int fx,int fz,int rot,BlueprintCatalog.Blueprint bp){
        // Candidate is a certified width-clipped rowhouse. Use its true projected cells,
        // not an assumed rectangular width for individual gables, dormers or stoops.
        if(blocked(fx+rx(0,3,rot),fz+rz(0,3,rot)))return false;
        for(long k:bp.columns.keySet()){int u=(int)(k>>32),v=(int)k;if(blocked(fx+rx(u,v,rot),fz+rz(u,v,rot)))return false;}
        for(int[] f:bp.floor_mask)if(blocked(fx+rx(f[0],f[1],rot),fz+rz(f[0],f[1],rot)))return false;
        return true;
    }
}
