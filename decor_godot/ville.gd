## Dessine la ville en 3D et enregistre les images de la simulation.
## Les images vont dans le dossier brut. Il faut ensuite lancer preparer_images.py.
## Sokhna Oumou DIOUF, avril 2025
extends Node3D

# ---------- réglages. Les distances sont en mètres.

const UP := Vector3.UP
const DR := 3.6                       # moitié de la largeur de la route
const TR := 2.3                       # largeur du trottoir
const ANGLE := 54.0                   # angle de la caméra
const HAUTEUR := 66.0                 # hauteur de ville visible à l'écran
const PIXELS := 800.0 / 66.0          # pixels par mètre
const VISE := Vector3(2, 0, 4)        # point au milieu de l'écran
const PLACE := Vector2(8, -11)        # centre du rond-point
const PONT := Vector2(6.35, 32.8)     # milieu du pont
const RUE_PONT := 1                   # rue qui passe sur le pont
const RUES_ARBRES := [0, 2, 8]        # rues bordées d'arbres
const H_REZ := 2.7                    # hauteur du rez-de-chaussée
const H_ETAGE := 2.3                  # hauteur d'un étage
const HORLOGE := {"x": 13.55, "z": -22.7, "hauteur": 7.4, "rayon": 1.42, "pente": 0.62}

## Points [x, z] par où passent la rivière et les rues.
const TRACE_RIVIERE := [[-95,7],[-70,13],[-42,17],[-18,26],[5,33],[30,32],[70,19],[95,13]]
const TRACES_RUES := [
	[[-95,-50],[-70,-42],[-40,-25],[-27,-19],[-12,-13.5],[8,-11],[35,-14.5],[70,-34],[95,-45]],
	[[4,-90],[1,-62],[-2,-41],[8,-11],[9.5,17],[2.5,48],[-6,75]],
	[[-95,-11],[-70,-5],[-45,-1],[-29,3],[-10,11.5],[9.5,17],[36,13],[70,1],[95,-5]],
	[[-27,-19],[-31,-8],[-29,3]],
	[[35,-14.5],[38,0],[36,13]],
	[[-32,-80],[-29,-43],[-27,-19]],
	[[35,-14.5],[38,-40],[35,-85]],
	[[-85,-62],[-60,-54],[-29,-43],[-2,-41],[18,-42],[38,-40],[80,-54]],
	[[-95,24],[-70,29],[-44,33],[-20,43],[2.5,48],[30,47],[70,34],[95,28]]
]

# ---------- couleurs

const PAVE := Color("d9cbb4")
const BORDURE := Color("f1e8d8")
const GOUDRON := Color("5c5b66")
const VITRE := Color("4c6675")
const MURS := ["f3e4ca","ecd2a4","e2b27a","dba493","c9cdb0","b4c6cc","f1ece2","c9785a","e9c3a8"]
const TOITS := ["b5644a","a8583f","bf7a5c","5f6f80","7f8f9c"]
const COULEURS_VOITURES := ["d8442f","f2b93b","2f8f96","f6f1e7","3f5f9a","e58a6a","8fb7a5","2f3a46"]
const COULEURS_BATEAUX := ["d8583f","2f7f86","f0c050","f4eee0"]

## Couleurs des passants : haut, pantalon, peau, cheveux.
const TENUES := [
	["d9583f","3c4660","e8bd99","3a2a24"],
	["2f7f86","5a4a44","b9825e","1f1c1e"],
	["e8b04a","2e3338","8a5a40","1f1c1e"],
	["f2ece0","3c4660","f0cdb0","c79a5a"],
	["6f5a96","2e3338","e8bd99","6b4630"],
	["c47a93","5a4a44","b9825e","3a2a24"]
]

## Transforme le numéro d'un objet en couleur. preparer_images.py fait le calcul inverse.
const CODE_NUMEROS := """shader_type spatial;
render_mode unshaded, cull_disabled;
instance uniform float arbre = 0.0;
varying flat float numero;
void vertex() { numero = UV2.x + arbre; }
void fragment() {
	float n = floor(numero + 0.5);
	ALBEDO = vec3(mod(n, 16.0), mod(floor(n / 16.0), 16.0), floor(n / 256.0)) / 15.0;
}"""

# ---------- ce qui est en train d'être construit

var R := RandomNumberGenerator.new()               # hasard de la ville
var hasard_vitres := RandomNumberGenerator.new()   # hasard des fenêtres allumées la nuit
var st: SurfaceTool                                # maillage des murs, du sol et des objets
var gl: SurfaceTool                                # maillage des vitres
var ea: SurfaceTool                                # maillage des lampes toujours allumées
var vi: SurfaceTool                                # maillage des vitres allumées la nuit
var num := 0                                       # numéro de l'objet en cours, 0 pour le sol
var pont := 0                                      # numéro du pont

# ---------- la ville

var croix := [Vector2(-27,-19), Vector2(-29,3), Vector2(9.5,17), Vector2(35,-14.5), Vector2(36,13),
	Vector2(-2,-41), Vector2(-29,-43), Vector2(38,-40), Vector2(2.5,48)]   # les carrefours
var routes := []                                   # milieu de chaque rue
var rues_larges := []                              # rues avec les trottoirs
var rues_etroites := []                            # rues sans les bords
var riv: PackedVector2Array                        # milieu de la rivière
var riv_poly: PackedVector2Array                   # forme de l'eau
var riv_large: PackedVector2Array                  # forme de l'eau avec les quais
var bats := []                                     # formes des immeubles au sol
var arbres := []
var lampes := []
var objets := []
var feux := []
var passages := []

# ---------- le rendu

var vp: SubViewport
var soleil: DirectionalLight3D
var env: Environment
var ciel: ProceduralSkyMaterial
var mat_mur: StandardMaterial3D
var mat_verre: StandardMaterial3D
var mat_vitre: StandardMaterial3D
var mat_lampe: StandardMaterial3D
var mat_arbre: StandardMaterial3D

## Transforme un code couleur en couleur.
func C(h: String) -> Color:
	return Color(h)

## Commence un nouveau maillage.
func nouveau() -> SurfaceTool:
	var s := SurfaceTool.new()
	s.begin(Mesh.PRIMITIVE_TRIANGLES)
	return s

## Ajoute un triangle. n est le côté visible.
func tri(s: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, n: Vector3, col: Color) -> void:
	if (b - a).cross(c - a).dot(n) > 0:
		var x := b
		b = c
		c = x
	for p in [a, b, c]:
		s.set_uv2(Vector2(num,0))
		s.set_normal(n)
		s.set_color(col)
		s.add_vertex(p)

## Ajoute un quadrilatère avec deux triangles.
func quad(s, a, b, c, d, ref: Vector3, col: Color) -> void:
	var n: Vector3 = (b - a).cross(c - a).normalized()
	if n.dot(ref) < 0:
		n = -n
	tri(s, a, b, c, n, col)
	tri(s, a, c, d, n, col)

## Ajoute un pavé. p est le centre et d la taille.
func cub(s, t: Transform3D, p: Vector3, d: Vector3, col: Color) -> void:
	var h := d / 2
	for ax in 3:
		for sg in [-1.0, 1.0]:
			var n := Vector3.ZERO
			n[ax] = sg
			var u := Vector3.ZERO
			u[(ax + 1) % 3] = h[(ax + 1) % 3]
			var v := Vector3.ZERO
			v[(ax + 2) % 3] = h[(ax + 2) % 3]
			var o := p + n * h[ax]
			quad(s, t * (o - u - v), t * (o + u - v), t * (o + u + v), t * (o - u + v), t.basis * n, col)

## Donne une épaisseur à un polygone : sol, trottoir, route.
func prisme(s, poly: PackedVector2Array, y0: float, y1: float, haut: Color, cote: Color) -> void:
	var ix := Geometry2D.triangulate_polygon(poly)
	for i in range(0, ix.size(), 3):
		var a := poly[ix[i]]
		var b := poly[ix[i+1]]
		var c := poly[ix[i+2]]
		tri(s, Vector3(a.x,y1,a.y), Vector3(b.x,y1,b.y), Vector3(c.x,y1,c.y), UP, haut)
	if y1 - y0 < 0.05:
		return
	var sens := -1.0 if Geometry2D.is_polygon_clockwise(poly) else 1.0
	for i in poly.size():
		var a := poly[i]
		var b := poly[(i+1) % poly.size()]
		var e := (b - a).normalized()
		var n := Vector3(e.y, 0, -e.x)
		if Geometry2D.is_point_in_polygon((a+b)/2 + Vector2(n.x,n.z)*0.02, poly):
			n = -n
		quad(s, Vector3(a.x,y0,a.y), Vector3(b.x,y0,b.y), Vector3(b.x,y1,b.y), Vector3(a.x,y1,a.y), n, cote)

## Donne les points d'un cercle.
func disque(c: Vector2, r: float, n := 64) -> PackedVector2Array:
	var p := PackedVector2Array()
	for i in n:
		p.append(c + Vector2.from_angle(TAU * i / n) * r)
	return p

## Fait passer une courbe par tous les points.
func courbe(pts: Array) -> PackedVector2Array:
	var o := PackedVector2Array()
	for i in pts.size() - 1:
		var a: Vector2 = pts[max(i-1,0)]
		var d: Vector2 = pts[min(i+2,pts.size()-1)]
		for k in 14:
			o.append(pts[i].cubic_interpolate(pts[i+1], a, d, k / 14.0))
	o.append(pts[-1])
	return o

## Donne le contour d'une rue à partir de son milieu.
func ruban(l: PackedVector2Array, demi: float) -> PackedVector2Array:
	return Geometry2D.offset_polyline(l, demi, Geometry2D.JOIN_ROUND, Geometry2D.END_BUTT)[0]

## Calcule la longueur d'une ligne.
func longueur(l) -> float:
	var s := 0.0
	for i in l.size()-1:
		s += l[i].distance_to(l[i+1])
	return s

## Donne le point et la direction à la distance s du début.
func au(l: PackedVector2Array, s: float) -> Array:
	for i in l.size()-1:
		var d := l[i].distance_to(l[i+1])
		if s <= d or i == l.size()-2:
			return [l[i].lerp(l[i+1], s/d), (l[i+1]-l[i]).normalized()]
		s -= d
	return []

## Place un objet en p, tourné vers z.
func repere(p: Vector2, z: Vector2, y := 0.0) -> Transform3D:
	var zz := Vector3(z.x,0,z.y)
	return Transform3D(Basis(UP.cross(zz), UP, zz), Vector3(p.x,y,p.y))

## Vérifie si deux polygones se touchent.
func touche(a, b) -> bool:
	return not Geometry2D.intersect_polygons(a, b).is_empty()

## Donne les quatre coins d'un rectangle tourné.
func rect(c: Vector2, z: Vector2, w: float, d: float) -> PackedVector2Array:
	var x := Vector2(z.y, -z.x)
	return PackedVector2Array([c-x*w/2-z*d/2, c+x*w/2-z*d/2, c+x*w/2+z*d/2, c-x*w/2+z*d/2])

## Change un peu une couleur au hasard.
func var_col(c: Color, k := 0.04) -> Color:
	var v := R.randf_range(-k, k)
	return Color(clampf(c.r+v,0,1), clampf(c.g+v,0,1), clampf(c.b+v,0,1))

## Ajoute un cylindre ou un cône.
func cyl(s, t: Transform3D, p: Vector3, r0: float, r1: float, h: float, col: Color, n := 14) -> void:
	for i in n:
		var a := TAU*i/n
		var b := TAU*(i+1)/n
		var u := Vector3(cos(a),0,sin(a))
		var v := Vector3(cos(b),0,sin(b))
		quad(s, t*(p+u*r0), t*(p+v*r0), t*(p+v*r1+UP*h), t*(p+u*r1+UP*h), t.basis*(u+v+UP*0.01), col)
		if r1 > 0.02:
			tri(s, t*(p+UP*h), t*(p+u*r1+UP*h), t*(p+v*r1+UP*h), (t.basis*UP).normalized(), col)

## Ajoute une boule.
func boule(s, c: Vector3, r: Vector3, col: Color, n := 10) -> void:
	for i in n:
		for j in n:
			var f := func(a, b):
				var th: float = PI*a/n
				var ph: float = TAU*b/n
				return Vector3(sin(th)*cos(ph), cos(th), sin(th)*sin(ph))
			var p := [f.call(i,j), f.call(i+1,j), f.call(i+1,j+1), f.call(i,j+1)]
			for k in [[0,1,2],[0,2,3]]:
				var m: Vector3 = (p[k[0]]+p[k[1]]+p[k[2]])
				var A: Vector3 = c+p[k[0]]*r
				var B: Vector3 = c+p[k[1]]*r
				var D: Vector3 = c+p[k[2]]*r
				var ord := [k[0],k[1],k[2]]
				if (B-A).cross(D-A).dot(m) > 0:
					ord = [k[0],k[2],k[1]]
				for q in ord:
					s.set_uv2(Vector2(num,0))
					s.set_normal(p[q])
					s.set_color(col)
					s.add_vertex(c+p[q]*r)

## Relie des sections entre elles. Sert pour les voitures et les bateaux.
func loft(s, t: Transform3D, sec: Array, col: Color, carre := 0.45) -> void:
	var n := 20
	var g := []
	for q in sec:
		var l := []
		for i in n:
			var a := TAU*i/n
			var cx := signf(cos(a))*pow(absf(cos(a)),carre)
			var cy := signf(sin(a))*pow(absf(sin(a)),carre)
			l.append(Vector3(cx*q[3], (q[1]+q[2])/2+cy*(q[2]-q[1])/2, q[0]))
		g.append(l)
	var nor := func(i, j):
		var i0: int = max(i-1,0)
		var i1: int = min(i+1,g.size()-1)
		var v: Vector3 = (g[i1][j]-g[i0][j]).cross(g[i][(j+1)%n]-g[i][(j+n-1)%n]).normalized()
		var c := Vector3(0,(sec[i][1]+sec[i][2])/2,sec[i][0])
		return v if v.dot(g[i][j]-c) > 0 else -v
	for i in g.size()-1:
		for j in n:
			var k := (j+1)%n
			for f in [[[i,j],[i+1,j],[i+1,k]],[[i,j],[i+1,k],[i,k]]]:
				var P := []
				var N := []
				for e in f:
					P.append(g[e[0]][e[1]])
					N.append(nor.call(e[0],e[1]))
				var o := [0,1,2]
				if (P[1]-P[0]).cross(P[2]-P[0]).dot(N[0]+N[1]+N[2]) > 0:
					o = [0,2,1]
				for e in o:
					s.set_uv2(Vector2(num,0))
					s.set_normal(t.basis*N[e])
					s.set_color(col)
					s.add_vertex(t*P[e])
	for i in [0, g.size()-1]:
		var c := Vector3(0,(sec[i][1]+sec[i][2])/2,sec[i][0])
		for j in n:
			tri(s, t*c, t*g[i][j], t*g[i][(j+1)%n], t.basis*Vector3(0,0,-1.0 if i==0 else 1.0), col)

# ---------- objets et immeubles

## Fait un prisme en deux parties : celle qui est sur le pont porte le numéro du pont.
func prisme_pont(poly: PackedVector2Array, y0: float, y1: float, haut: Color, cote: Color) -> void:
	var zone := ruban(riv,7.4)
	for q in Geometry2D.clip_polygons(poly,zone):
		prisme(st,q,y0,y1,haut,cote)
	num = pont
	for q in Geometry2D.intersect_polygons(poly,zone):
		prisme(st,q,y0,y1,haut,cote)
	num = 0

## Donne un numéro à un objet qui peut cacher une voiture.
func objet(p: Vector2, demi := 0.0, pente := 0.0) -> void:
	num = objets.size() + 1
	objets.append({"x": p.x, "z": p.y, "demi": demi, "pente": pente})

## Choisit si une fenêtre sera allumée la nuit.
func vitre() -> SurfaceTool:
	return vi if hasard_vitres.randf() < 0.45 else gl

## Construit un immeuble avec ses fenêtres, son rez-de-chaussée et son toit.
## c est le centre, z la direction de la façade, w la largeur, d la profondeur et et le nombre d'étages.
func batiment(c: Vector2, z: Vector2, w: float, d: float, et: int) -> void:
	var t := repere(c, z, 0.1)
	var axe := Vector2(z.y, -z.x) if absf(z.y) > absf(z.x) else z
	objet(c, (absf(z.y)*w + absf(z.x)*d)/2, axe.y/axe.x)
	var mur := var_col(C(MURS[R.randi() % MURS.size()]))
	var clair := mur.lerp(Color.WHITE, 0.55)
	var h := H_REZ + H_ETAGE*(et-1)
	var toit := var_col(C(TOITS[R.randi() % TOITS.size()]), 0.03)
	var bout := R.randf() < 0.6 and et > 1
	cub(st, t, Vector3(0,h/2,0), Vector3(w,h,d), mur)
	cub(st, t, Vector3(0,0.2,0), Vector3(w+0.12,0.4,d+0.12), mur.darkened(0.3))
	cub(st, t, Vector3(0,h,0), Vector3(w+0.4,0.22,d+0.4), clair)
	if et > 1:
		cub(st, t, Vector3(0,H_REZ-0.05,0), Vector3(w+0.16,0.16,d+0.16), clair)
	var volet: Color = C(["5d7f78","7d95a5","a65a44","6b7a58","e8e2d4"][R.randi()%5])
	for k in 4:
		var tf := t * Transform3D(Basis(UP, PI/2*k), Vector3.ZERO)
		if k%2 == 0:
			facade(tf, w, d, et, k==0, clair, volet)
		else:
			facade(tf, d, w, et, false, clair, volet)
	if bout:
		boutique(t, w, d/2)
	else:
		entree(t, w, d/2, clair, volet)
	var y0 := h+0.1
	var genre := R.randf()
	if genre < 0.55:
		toit_pentu(t, w, d, y0, mur, toit)
	elif genre < 0.82:
		toit_mansarde(t, w, d, y0, clair, toit)
	else:
		terrasse(t, w, d, y0, clair)
	if genre < 0.82:
		cheminees(t, w, d, y0)
	num = 0

## Pose les fenêtres d'un côté de l'immeuble. Devant, le rez-de-chaussée est fait à part.
func facade(t: Transform3D, largeur: float, prof: float, et: int, devant: bool, clair: Color, volet: Color) -> void:
	var n := int((largeur-0.7)/1.55)
	for e in et:
		if e == 0 and devant:
			continue
		for i in n:
			var x := (i-(n-1)/2.0)*(largeur-0.5)/n
			var y := 1.45 if e==0 else H_REZ+H_ETAGE*(e-1)+1.2
			fenetre(t, Vector3(x,y,prof/2), clair, volet)
			if devant and R.randf()<0.4:
				jardiniere(t, Vector3(x,y,prof/2))

## Pose une fenêtre avec son cadre et ses volets. Certaines sont déjà allumées le jour.
func fenetre(t: Transform3D, p: Vector3, clair: Color, volet: Color) -> void:
	cub(st, t, p+Vector3(0,0,0.02), Vector3(0.92,1.42,0.12), clair)
	var allume := R.randf() < 0.13
	if allume:
		cub(ea, t, p+Vector3(0,0,0.05), Vector3(0.7,1.2,0.1), C("ffd28a"))
	else:
		cub(vitre(), t, p+Vector3(0,0,0.05), Vector3(0.7,1.2,0.1), VITRE)
	cub(st, t, p+Vector3(0,0,0.1), Vector3(0.05,1.2,0.04), clair)
	cub(st, t, p+Vector3(0,0.1,0.1), Vector3(0.7,0.05,0.04), clair)
	for sx in [-1,1]:
		cub(st, t, p+Vector3(sx*0.6,0,0.05), Vector3(0.26,1.3,0.08), volet)

## Pose un bac à fleurs sous une fenêtre.
func jardiniere(t: Transform3D, p: Vector3) -> void:
	cub(st, t, p+Vector3(0,-0.76,0.2), Vector3(0.95,0.2,0.3), C("a5543c"))
	for b in 4:
		var rayon := Vector3.ONE*R.randf_range(0.12,0.17)
		var c: Color = C(["d9596b","f0a7a0","f5efe2","7ea06a"][R.randi()%4])
		boule(st, t*(p+Vector3(-0.34+b*0.23,-0.6,0.22)), rayon, c, 5)

## Fait une boutique avec sa vitrine et son store. f est la distance de la façade au centre.
func boutique(t: Transform3D, w: float, f: float) -> void:
	var cb: Color = C(["2f5d5a","8f3f3a","31496b","c98a3a","51603f"][R.randi()%5])
	cub(st, t, Vector3(0,1.35,f+0.06), Vector3(w-0.35,2.5,0.14), cb)
	cub(ea if R.randf()<0.4 else vi, t, Vector3(-0.55,1.25,f+0.12), Vector3(w-2.3,1.7,0.1), C("e9c58f"))
	cub(st, t, Vector3(w/2-0.95,1.12,f+0.12), Vector3(0.95,2.0,0.1), cb.lightened(0.25))
	var bandes := int((w-0.5)/0.5)
	for i in bandes:
		var x0 := -(w-0.5)/2 + i*(w-0.5)/bandes
		var x1 := x0+(w-0.5)/bandes
		var c: Color = cb.lightened(0.12) if i%2==0 else C("f6eee0")
		var haut := [t*Vector3(x0,2.65,f+0.1), t*Vector3(x1,2.65,f+0.1)]
		var bord := [t*Vector3(x0,2.15,f+1.3), t*Vector3(x1,2.15,f+1.3)]
		var bas := [t*Vector3(x0,1.93,f+1.3), t*Vector3(x1,1.93,f+1.3)]
		quad(st, haut[0], haut[1], bord[1], bord[0], t.basis*Vector3(0,1,0.4), c)
		quad(st, bord[0], bord[1], bas[1], bas[0], t.basis*Vector3(0,0,1), c)

## Fait une porte d'entrée avec une fenêtre de chaque côté.
func entree(t: Transform3D, w: float, f: float, clair: Color, volet: Color) -> void:
	cub(st, t, Vector3(0,1.1,f+0.05), Vector3(1.25,2.2,0.16), clair)
	cub(st, t, Vector3(0,1.05,f+0.1), Vector3(0.95,2.0,0.14), volet.darkened(0.25))
	for sx in [-1,1]:
		var x: float = sx*(w/4+0.35)
		cub(st, t, Vector3(x,1.45,f+0.02), Vector3(1.0,1.4,0.12), clair)
		cub(vitre(), t, Vector3(x,1.45,f+0.06), Vector3(0.78,1.18,0.1), VITRE)

## Fait un toit à deux pentes avec des rangées de tuiles. y0 est la hauteur du bas du toit.
func toit_pentu(t: Transform3D, w: float, d: float, y0: float, mur: Color, toit: Color) -> void:
	var a := w/2+0.35
	var b := d/2+0.35
	var ht := R.randf_range(1.9,2.6)
	var r := 0.0 if R.randf()<0.5 else minf(a*0.55,2.0)
	var gauche := t*Vector3(-a+r,y0+ht,0)
	var droite := t*Vector3(a-r,y0+ht,0)
	var rangs := 9
	var de := UP*0.07
	for sz in [-1.0,1.0]:
		var p := t*Vector3(-a,y0,sz*b)
		var q := t*Vector3(a,y0,sz*b)
		for i in rangs:
			var p0 := p.lerp(gauche,float(i)/rangs)
			var q0 := q.lerp(droite,float(i)/rangs)
			var p1 := p.lerp(gauche,float(i+1)/rangs)
			var q1 := q.lerp(droite,float(i+1)/rangs)
			quad(st, p0+de, q0+de, q1+de*0.2, p1+de*0.2, t.basis*Vector3(0,1,sz), var_col(toit,0.025))
			quad(st, p0+de, q0+de, q0-de, p0-de, t.basis*Vector3(0,-0.2,sz), toit.darkened(0.25))
	for sx in [-1.0,1.0]:
		var p := t*Vector3(sx*a,y0,-b)
		var q := t*Vector3(sx*a,y0,b)
		var pointe := droite if sx>0 else gauche
		var n: Vector3 = (q-p).cross(pointe-p).normalized()
		if n.dot(t.basis*Vector3(sx,0.1,0))<0:
			n=-n
		tri(st,p,q,pointe,n, mur if r==0.0 else toit.darkened(0.05))
	cub(st, t, Vector3(0,y0+ht,0), Vector3((a-r)*2,0.16,0.22), toit.darkened(0.15))

## Fait un toit plat en haut et penché sur les côtés, avec des lucarnes.
func toit_mansarde(t: Transform3D, w: float, d: float, y0: float, clair: Color, toit: Color) -> void:
	var a := w/2+0.35
	var b := d/2+0.35
	var ht := 1.9
	var k := 0.75
	var ar := C("66778a") if R.randf()<0.7 else toit
	var bas := [Vector3(-a,y0,-b),Vector3(a,y0,-b),Vector3(a,y0,b),Vector3(-a,y0,b)]
	var hau := [Vector3(-a+k,y0+ht,-b+k),Vector3(a-k,y0+ht,-b+k),Vector3(a-k,y0+ht,b-k),Vector3(-a+k,y0+ht,b-k)]
	for i in 4:
		var j := (i+1)%4
		quad(st,t*bas[i],t*bas[j],t*hau[j],t*hau[i],t.basis*(bas[i]+bas[j]-Vector3(0,y0*2-0.5,0)),ar)
	quad(st,t*hau[0],t*hau[1],t*hau[2],t*hau[3],UP,ar.lightened(0.18))
	var nl := int(w/2.1)
	for sz in [-1.0,1.0]:
		for i in nl:
			var x := (i-(nl-1)/2.0)*(w-1.0)/nl
			cub(st,t,Vector3(x,y0+0.85,sz*(b-0.55)),Vector3(1.0,1.4,1.0),clair)
			cub(vitre(),t,Vector3(x,y0+0.85,sz*(b-0.08)),Vector3(0.7,1.05,0.1),VITRE)
			cub(st,t,Vector3(x,y0+1.6,sz*(b-0.5)),Vector3(1.2,0.14,1.2),ar.darkened(0.2))

## Fait un toit plat avec un petit mur, des plantes et un parasol.
func terrasse(t: Transform3D, w: float, d: float, y0: float, clair: Color) -> void:
	cub(st,t,Vector3(0,y0+0.05,0),Vector3(w-0.1,0.12,d-0.1),C("cbb596"))
	for sx in [-1,1]:
		cub(st,t,Vector3(sx*(w/2),y0+0.35,0),Vector3(0.25,0.8,d+0.25),clair)
	for sz in [-1,1]:
		cub(st,t,Vector3(0,y0+0.35,sz*(d/2)),Vector3(w+0.25,0.8,0.25),clair)
	for i in 9:
		var x := R.randf_range(-w/2+0.7,w/2-0.7)
		var z: float = (d/2-0.7)*(1 if R.randf()<0.5 else -1)
		cub(st,t,Vector3(x,y0+0.35,z),Vector3(0.6,0.5,0.6),C("b06a48"))
		boule(st,t*Vector3(x,y0+0.9,z),Vector3(0.5,0.5,0.5)*R.randf_range(0.8,1.2),var_col(C("6f9a5c")),7)
	parasol(t*Vector3(R.randf_range(-1,1),y0,0),C("e8734f"))

## Pose une ou deux cheminées sur le toit.
func cheminees(t: Transform3D, w: float, d: float, y0: float) -> void:
	for i in R.randi_range(1,2):
		var x := R.randf_range(-w/2+0.8,w/2-0.8)
		cub(st,t,Vector3(x,y0+2.0,-d*0.18),Vector3(0.75,1.9,0.55),C("b98568"))
		cub(st,t,Vector3(x,y0+3.0,-d*0.18),Vector3(0.9,0.14,0.7),C("8b5f4a"))
		for m in [-0.18,0.18]:
			cyl(st,t,Vector3(x+m,y0+3.05,-d*0.18),0.11,0.1,0.35,C("c2623f"),8)

## Pose un parasol avec une table et des tabourets.
func parasol(p: Vector3, c: Color) -> void:
	var seul := num == 0
	if seul:
		objet(Vector2(p.x,p.z))
	var t := Transform3D(Basis(UP,R.randf()*TAU),p)
	cyl(st,t,Vector3.ZERO,0.04,0.04,2.0,C("efe7d8"),6)
	for i in 8:
		var a := TAU*i/8
		var b := TAU*(i+1)/8
		var haut := t*Vector3(0,2.25,0)
		var p1 := t*Vector3(cos(a)*1.15,1.8,sin(a)*1.15)
		var p2 := t*Vector3(cos(b)*1.15,1.8,sin(b)*1.15)
		quad(st,haut,p1,p2,haut,UP,c if i%2==0 else C("fbf3e6"))
	cyl(st,t,Vector3(0,0.62,0),0.42,0.42,0.06,C("f4ecdc"),12)
	for i in 3:
		cub(st,t*Transform3D(Basis(UP,TAU*i/3),Vector3.ZERO),Vector3(0.72,0.25,0),Vector3(0.32,0.5,0.32),C("8c5a3c"))
	if seul:
		num = 0

## Construit un modèle d'arbre.
func arbre_mesh(k: int) -> ArrayMesh:
	var s := nouveau()
	cyl(s,Transform3D.IDENTITY,Vector3.ZERO,0.17,0.1,2.0,C("7a5a44"),8)
	var base: Color = C(["7ba05b","6b9660","8dab5e","5f8f66","c8a04e","88a866"][k])
	var amas := []
	for i in 7:
		var ou := Vector3(R.randf_range(-0.85,0.85),R.randf_range(2.0,3.5),R.randf_range(-0.85,0.85))
		amas.append([ou,R.randf_range(0.7,1.05)])
	amas.append([Vector3(0,2.8,0),1.35])
	for m in amas:
		boule(s,m[0],Vector3.ONE*m[1]*0.9,base.darkened(0.25),8)
		for i in 170:
			var n := Vector3(R.randfn(),R.randfn(),R.randfn()).normalized()
			var p: Vector3 = m[0]+n*m[1]*R.randf_range(0.88,1.08)
			var nn: Vector3 = (p-Vector3(0,2.5,0)).normalized().lerp(n,0.4).normalized()
			var d1 := Vector3(R.randfn(),R.randfn(),R.randfn())
			var d2 := Vector3(R.randfn(),R.randfn(),R.randfn())
			var u := (n+d2*0.5).cross(d1).normalized()*0.17
			var v := n.cross(u).normalized()*0.12
			var c := var_col(base.lightened(clampf((p.y-2.4)*0.12,0,0.25)),0.05)
			tri(s,p-u,p+v,p+u,nn,c)
			tri(s,p-u,p-v,p+u,nn,c)
	return s.commit()

## Construit une voiture tournée vers z.
func voiture(col: Color) -> void:
	var t := Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*1.12), Vector3.ZERO)
	loft(gl,t,[[-2.1,.45,.75,.55],[-2.03,.32,.9,.82],[-1.5,.25,1.0,.92],
		[0,.25,1.0,.95],[1.1,.25,.95,.93],[1.8,.3,.82,.86],[2.08,.4,.66,.6]],col)
	loft(gl,t,[[-1.62,.85,.97,.6],[-1.1,.8,1.42,.73],[-.2,.8,1.5,.75],[.35,.8,1.43,.73],[1.15,.8,.95,.68]],C("26333d"),0.6)
	loft(gl,t,[[-1.05,1.36,1.47,.6],[-.2,1.4,1.56,.66],[.3,1.36,1.47,.6]],col,0.6)
	for x in [-0.86,0.86]:
		for z in [-1.28,1.3]:
			var w := t*Transform3D(Basis(Vector3(0,0,1),PI/2),Vector3(x+0.11,0.33,z))
			cyl(st,w,Vector3.ZERO,0.34,0.34,0.22,C("23252b"),12)
			cyl(st,w,Vector3(0,-0.01,0),0.18,0.18,0.24,C("b9bec4"),10)
		cub(ea,t,Vector3(x*0.7,0.66,2.02),Vector3(0.3,0.14,0.12),C("fff3d0"))
		cub(ea,t,Vector3(x*0.75,0.74,-2.05),Vector3(0.32,0.13,0.1),C("e2352f"))

## Construit un piéton. pas est l'angle des jambes.
func pieton(haut: Color, bas: Color, peau: Color, cheveux: Color, pas: float) -> void:
	var t := Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*1.12), Vector3.ZERO)
	for x in [-0.11,0.11]:
		var jambe := t*Transform3D(Basis(Vector3(1,0,0), signf(x)*pas), Vector3(x,0.75,0))
		cyl(st,jambe,Vector3(0,-0.75,0),0.09,0.1,0.75,bas,6)
		var bras := t*Transform3D(Basis(Vector3(1,0,0), -signf(x)*pas), Vector3(x*2.3,1.3,0))
		cyl(st,bras,Vector3(0,-0.55,0),0.06,0.07,0.55,haut.darkened(0.1),6)
	cyl(st,t,Vector3(0,0.7,0),0.23,0.17,0.65,haut,8)
	boule(st,t*Vector3(0,1.58,0),Vector3.ONE*0.2,peau,7)
	boule(st,t*Vector3(0,1.66,-0.03),Vector3(0.22,0.18,0.22),cheveux,6)

## Construit la barrière d'une rue fermée.
func barriere() -> void:
	var t := Transform3D.IDENTITY
	for x in [-2.6,2.6]:
		cub(st,t,Vector3(x,0.55,0),Vector3(0.16,1.1,0.16),C("5b5f68"))
		cub(st,t,Vector3(x,0.06,0),Vector3(0.3,0.12,1.0),C("5b5f68"))
		boule(ea,Vector3(x,1.25,0),Vector3.ONE*0.17,C("ffb52e"),7)
	for i in 10:
		cub(st,t,Vector3((i-4.5)*0.66,0.8,0),Vector3(0.66,0.42,0.12),C("e2553c") if i%2==0 else C("f8f2e6"))

## Pose un lampadaire.
func lampe(p: Vector2, y := 0.15) -> void:
	var seule := num == 0
	if seule:
		objet(p)
	var t := Transform3D(Basis.IDENTITY,Vector3(p.x,y,p.y))
	cyl(st,t,Vector3.ZERO,0.14,0.06,3.4,C("34424a"),8)
	lampes.append(t.origin+UP*3.5)
	boule(ea,t.origin+UP*3.6,Vector3.ONE*0.24,C("fff0cf"),8)
	cyl(st,t,Vector3(0,3.8,0),0.24,0.05,0.16,C("34424a"),8)
	if seule:
		num = 0

## Pose l'horloge de la place, sans ses aiguilles. La simulation dessine les aiguilles.
func horloge() -> void:
	objet(Vector2(HORLOGE.x,HORLOGE.z))
	var t := Transform3D(Basis.IDENTITY,Vector3(HORLOGE.x,0.16,HORLOGE.z))
	var vert := C("2f4a4a")
	var dore := C("d9a441")
	# bac à fleurs
	cyl(st,t,Vector3.ZERO,1.12,1.18,0.42,C("e9dcc4"),28)
	cyl(st,t,Vector3(0,.42,0),1.02,1.02,0.04,C("7a5a44"),28)
	for k in 14:
		var a := TAU*k/14
		var rayon := Vector3.ONE*(.25 if k%2==0 else .21)
		boule(st,t*Vector3(cos(a)*.82,.55,sin(a)*.82),rayon,C(["6f9658","e2756a","7f9f58","f4d27a"][k%4]),7)
	# pied
	cyl(st,t,Vector3(0,.4,0),0.36,0.26,0.6,vert,16)
	cyl(st,t,Vector3(0,1.0,0),0.17,0.13,5.1,vert,14)
	for y in [1.0,1.7,5.2]:
		cyl(st,t,Vector3(0,y,0),0.23,0.23,0.12,dore,14)
	cyl(st,t,Vector3(0,5.8,0),0.14,0.42,0.35,dore,16)
	# cadran penché vers nous
	var n := Vector3(0,sin(HORLOGE.pente),cos(HORLOGE.pente))
	var x := Vector3(1,0,0)
	var d := Transform3D(Basis(x,n,x.cross(n)),Vector3(HORLOGE.x,HORLOGE.hauteur,HORLOGE.z))
	cyl(st,d,Vector3(0,-.55,0),1.5,1.72,.5,vert,44)
	cyl(st,d,Vector3(0,-.06,0),1.72,1.62,.1,dore,44)
	cyl(ea,d,Vector3(0,.0,0),HORLOGE.rayon,HORLOGE.rayon,.06,C("fbf3df"),44)
	for k in 12:
		var r := d*Transform3D(Basis(UP,-TAU*k/12),Vector3.ZERO)
		var grand := k%3 == 0
		cub(st,r,Vector3(0,.07,-1.18),Vector3(.15 if grand else .08,.03,.32 if grand else .18),vert)
	# décor du haut
	for k in [-1,0,1]:
		var p := d*Vector3(k*.55,-.25,-1.72-(.16 if k==0 else 0.0))
		boule(st,p,Vector3.ONE*(.27 if k==0 else .17),dore,10)
	num = 0
	lampes.append(Vector3(HORLOGE.x,4.6,HORLOGE.z+2.2))

## Pose un feu éteint. La lampe est allumée par la simulation.
func feu(p: Vector2, croisement: int, rue: int, sens: float) -> void:
	objet(p)
	var t := repere(p, Vector2(0,1), 0.15)
	cyl(st,t,Vector3.ZERO,0.09,0.08,2.6,C("2d343c"),8)
	cub(st,t,Vector3(0,3.15,0),Vector3(0.62,1.65,0.4),C("2d343c"))
	for i in 3:
		boule(st,t*Vector3(0,3.65-i*0.5,0.2),Vector3.ONE*0.2,C("4a4f58"),7)
	feux.append({"x": p.x, "z": p.y, "carrefour": croisement, "rue": rue, "sens": sens})
	num = 0

## Construit un bateau posé sur l'eau, tourné vers z.
func bateau(c: Color) -> void:
	var t := Transform3D.IDENTITY
	loft(st,t,[[-3.4,0,.5,.9],[-3.2,0,.55,1.15],[0,0,.55,1.3],[2,0,.65,1.0],[3.6,.3,.9,.08]],c,0.5)
	cub(st,t,Vector3(0,.58,-0.6),Vector3(1.9,.1,4.6),C("c79a68"))
	cub(st,t,Vector3(0,1.1,-1.2),Vector3(1.5,1.0,2.2),C("f6efe2"))
	cub(gl,t,Vector3(0,1.22,-1.2),Vector3(1.54,.45,1.8),C("33505e"))
	cub(st,t,Vector3(0,1.65,-1.2),Vector3(1.8,.12,2.6),c)

## Vérifie qu'un point est loin des carrefours et de la place.
func loin(p: Vector2, d: float) -> bool:
	for c in croix:
		if p.distance_to(c) < d:
			return false
	return p.distance_to(PLACE) > d+6

## Crée une matière. rug est la rugosité.
func mat(rug: float, spec := 0.3) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = rug
	m.metallic_specular = spec
	return m

## Ajoute un maillage dans la scène.
func pose(m: Mesh, ma: Material, p := Vector3.ZERO, ry := 0.0, e := 1.0) -> void:
	var i := MeshInstance3D.new()
	i.mesh = m
	i.material_override = ma
	i.position = p
	i.rotation.y = ry
	i.scale = Vector3.ONE*e
	if num > 0:
		i.set_meta("numero", num)
	vp.add_child(i)

## Construit la ville sans les voitures ni les passants.
## L'ordre compte : le hasard est toujours tiré dans le même ordre pour garder la même ville.
func construire() -> void:
	R.seed = 11
	hasard_vitres.seed = 5
	vi = nouveau()
	st = nouveau()
	gl = nouveau()
	ea = nouveau()
	tracer_rues()
	faire_sol()
	faire_rues()
	faire_place()
	faire_marquages()
	faire_pont()
	placer_batiments()
	border_rues()
	placer_parasols()
	faire_jardins()
	horloge()
	for i in 4:
		R.randf()  # quatre tirages en plus, sinon les arbres changent
	var modeles := []
	for k in 5:
		modeles.append(arbre_mesh(k))
	poser()
	planter_arbres(modeles)
	faire_eau()

## Trace les rues et la rivière, avec les zones où on ne peut pas construire.
func tracer_rues() -> void:
	riv = courbe(points(TRACE_RIVIERE))
	riv_poly = ruban(riv,6.5)
	riv_large = ruban(riv,8.6)
	for trace in TRACES_RUES:
		var r := courbe(points(trace))
		routes.append(r)
		rues_larges.append(ruban(r,DR+TR-0.05))
		rues_etroites.append(ruban(r,DR-0.9))

## Transforme une liste de paires [x, z] en points.
func points(liste: Array) -> Array:
	return liste.map(func(p): return Vector2(p[0],p[1]))

## Fait l'herbe et les quais. La rivière reste vide.
func faire_sol() -> void:
	var sol := PackedVector2Array([Vector2(-90,-85),Vector2(90,-85),Vector2(90,72),Vector2(-90,72)])
	for p in Geometry2D.clip_polygons(sol,riv_poly):
		prisme(st,p,-3,0,C("9bb26f"),C("b9a78c"))
	for p in Geometry2D.offset_polyline(riv,7.3,Geometry2D.JOIN_ROUND,Geometry2D.END_BUTT):
		for q0 in Geometry2D.clip_polygons(p,riv_poly):
			for q in Geometry2D.clip_polygons(q0,ruban(routes[RUE_PONT],DR+TR)):
				prisme(st,q,-3,0.45,C("e8dcc6"),C("c4b296"))

## Fait les trottoirs, les bordures et la route. Chaque rue est un peu plus haute que celle d'avant.
func faire_rues() -> void:
	for i in routes.size():
		var y := 0.001*i
		if i == RUE_PONT:
			objet(PONT)
			pont = num
			num = 0
			objets[pont-1]["pont"] = true
			prisme_pont(ruban(routes[i],DR+TR),-0.6,0.15+y,PAVE,C("cdbb9e"))
			prisme_pont(ruban(routes[i],DR+0.22),0.1,0.17+y,BORDURE,BORDURE)
		else:
			prisme(st,ruban(routes[i],DR+TR),0.0,0.15+y,PAVE,C("cdbb9e"))
			prisme(st,ruban(routes[i],DR+0.22),0.1,0.17+y,BORDURE,BORDURE)
	for i in routes.size():
		if i == RUE_PONT:
			prisme_pont(ruban(routes[i],DR),0.1,0.19+0.001*i,GOUDRON,GOUDRON)
		else:
			prisme(st,ruban(routes[i],DR),0.1,0.19+0.001*i,GOUDRON,GOUDRON)

## Fait le rond-point avec sa fontaine, ses arbres, ses lampadaires et ses bancs.
func faire_place() -> void:
	prisme(st,disque(PLACE,15),0,0.16,PAVE,PAVE)
	prisme(st,disque(PLACE,11.2),0.1,0.2,BORDURE,PAVE)
	prisme(st,disque(PLACE,11.0),0.1,0.22,GOUDRON,PAVE)
	prisme(st,disque(PLACE,6.0),0,0.4,BORDURE,C("d8cbb5"))
	for k in 6:
		var c := C("d9b48e") if k%2==0 else C("ead6b8")
		prisme(st,disque(PLACE,5.75-k*0.55),0.3,0.41+k*0.004,c,PAVE)
	fontaine()
	for i in 8:
		arbres.append([PLACE+Vector2.from_angle(TAU*(i+0.5)/8)*4.9,0.6,0.4])
		var dir := Vector2.from_angle(TAU*i/8)
		if i%2==0:
			lampe(PLACE+dir*5.2,0.4)
		var t := repere(PLACE+dir*3.7,dir,0.4)
		cub(st,t,Vector3(0,0.4,0),Vector3(1.6,0.1,0.5),C("9a6440"))
		for x in [-0.6,0.6]:
			cub(st,t,Vector3(x,0.2,0),Vector3(0.1,0.4,0.4),C("34424a"))

## Construit la fontaine au milieu de la place.
func fontaine() -> void:
	var t := Transform3D(Basis.IDENTITY,Vector3(PLACE.x,0.4,PLACE.y))
	cyl(st,t,Vector3.ZERO,2.7,2.7,0.7,C("efe6d6"),40)
	cyl(gl,t,Vector3(0,0.02,0),2.4,2.4,0.72,C("5fb0b8"),40)
	cyl(st,t,Vector3.ZERO,0.5,0.3,2.0,C("e6dcca"),16)
	cyl(st,t,Vector3(0,1.9,0),0.3,1.3,0.35,C("efe6d6"),24)
	cyl(gl,t,Vector3(0,2.0,0),1.1,1.12,0.28,C("7cc4c8"),24)
	cyl(st,t,Vector3(0,2.2,0),0.18,0.12,0.9,C("e6dcca"),10)
	cyl(st,t,Vector3(0,3.0,0),0.1,0.55,0.2,C("efe6d6"),16)

## Peint les lignes au milieu des rues et les passages piétons.
func faire_marquages() -> void:
	for i in routes.size():
		ligne_milieu(i)
		for c in croix+[PLACE]:
			for sg in [-1.0,1.0]:
				passage_pieton(i,c,sg)

## Peint la ligne en pointillés d'une rue.
func ligne_milieu(rue: int) -> void:
	var r: PackedVector2Array = routes[rue]
	var s := 0.0
	while s < longueur(r):
		var q := au(r,s)
		if loin(q[0],9.0):
			num = pont if Geometry2D.is_point_in_polygon(q[0],ruban(riv,7.4)) else 0
			cub(st,repere(q[0],q[1]),Vector3(0,0.2+0.001*rue,0),Vector3(0.14,0.03,1.3),C("f4efe6"))
		s += 3.0
	num = 0

## Donne la distance sur la rue du point le plus proche du carrefour c, ou -1 si la rue n'y passe pas.
func distance_carrefour(r: PackedVector2Array, c: Vector2) -> float:
	var trouve := -1.0
	var mini := 99.0
	var s := 0.0
	while s < longueur(r):
		var ecart: float = au(r,s)[0].distance_to(c)
		if ecart < mini:
			mini = ecart
			trouve = s
		s += 0.5
	return trouve if mini <= 2.5 else -1.0

## Dit si un passage piéton tomberait trop près d'un autre carrefour ou de la place.
func passage_gene(p: Vector2, c: Vector2) -> bool:
	if c != PLACE and p.distance_to(PLACE) < 15.0:
		return true
	for autre in croix:
		if autre != c and p.distance_to(autre) < (13.0 if c==PLACE else 6.5):
			return true
	return false

## Peint un passage piéton avec sa ligne d'arrêt, et pose le feu. sg dit de quel côté du carrefour on est.
func passage_pieton(rue: int, c: Vector2, sg: float) -> void:
	var r: PackedVector2Array = routes[rue]
	var centre := distance_carrefour(r,c)
	var s := centre+sg*(14.0 if c==PLACE else 7.2)
	if centre < 0 or s < 0.5 or s > longueur(r)-0.5:
		return
	var q := au(r,s)
	if passage_gene(q[0],c):
		return
	var t := repere(q[0],q[1])
	for b in 7:
		cub(st,t,Vector3((b-3)*0.98,0.215+0.001*rue,0),Vector3(0.52,0.03,2.1),C("f7f2e8"))
	cub(st,t,Vector3(sg*1.75,0.215,sg*1.7),Vector3(3.2,0.03,0.25),C("f7f2e8"))
	passages.append({"x": q[0].x, "z": q[0].y, "dx": q[1].x, "dz": q[1].y,
		"carrefour": croix.find(c), "rue": rue, "sens": sg})
	if c != PLACE:
		var vers: Vector2 = -q[1]*sg
		feu(q[0]+Vector2(-vers.y,vers.x)*(DR+0.6)-vers*1.5,croix.find(c),rue,sg)

## Fait les murets, les lampadaires et les piles du pont.
func faire_pont() -> void:
	num = pont
	var r: PackedVector2Array = routes[RUE_PONT]
	for sg in [-1.0,1.0]:
		var bord := PackedVector2Array()
		var s := 0.0
		while s < longueur(r):
			var q := au(r,s)
			if Geometry2D.is_point_in_polygon(q[0],ruban(riv,8.0)):
				bord.append(q[0]+Vector2(-q[1].y,q[1].x)*sg*(DR+TR-0.15))
			s += 0.7
		if bord.size()>2:
			prisme(st,ruban(bord,0.24),-0.9,1.0,C("efe4d0"),C("d9c8ac"))
			for k in [0,bord.size()/2,bord.size()-1]:
				cub(st,repere(bord[k],Vector2(0,1)),Vector3(0,0.3,0),Vector3(0.8,2.2,0.8),C("efe4d0"))
				lampe(bord[k],1.3)
	for k in [-2.2,2.2]:
		var t := repere(PONT+Vector2(-0.2*k,k),Vector2(-0.2,1).normalized())
		cub(st,t,Vector3(0,-1.6,0),Vector3(11.4,2.6,1.1),C("cbb99c"))
	num = 0

## Dit si une forme touche au moins une forme de la liste.
func touche_une(forme: PackedVector2Array, liste: Array) -> bool:
	return liste.any(func(autre): return touche(forme,autre))

## Dit si un immeuble cacherait une route à l'écran. f est sa forme au sol et et son nombre d'étages.
func cache_une_rue(f: PackedVector2Array, et: int) -> bool:
	var haut: float = 0.72*(H_REZ+H_ETAGE*(et-1)+1.6)
	var g := PackedVector2Array()
	for p in f:
		g.append(p)
		g.append(p-Vector2(0,haut))
	var ecran := Geometry2D.convex_hull(g)
	ecran.remove_at(ecran.size()-1)
	return touche_une(ecran,rues_etroites) or touche(ecran,disque(PLACE,10.4,24))

## Place les immeubles des deux côtés de chaque rue. On commence par les rues les plus visibles.
func placer_batiments() -> void:
	for i in [0,7,2,8,1,5,6,3,4]:
		for sg in [-1.0,1.0]:
			var s := 1.0
			while s < longueur(routes[i])-8:
				s += essayer_batiment(routes[i],s,sg)

## Essaie de poser un immeuble à la distance s de la rue. Renvoie de combien il faut avancer ensuite.
## S'il cache une route, on enlève des étages. S'il n'en reste plus, on met deux arbres.
func essayer_batiment(r: PackedVector2Array, s: float, sg: float) -> float:
	var w := R.randf_range(5.4,8.4)
	var d := R.randf_range(6.4,7.6)
	var q := au(r,s+w/2)
	var z: Vector2 = Vector2(-q[1].y,q[1].x)*sg
	var c: Vector2 = q[0]-z*(DR+TR+d/2+0.1)
	if absf(c.x)>66 or c.y>62 or c.y<-66:
		return 3.0
	var f := rect(c,z,w-0.1,d)
	if touche(f,riv_large) or touche(f,disque(PLACE,15.2,24)) or touche_une(f,rues_larges):
		return 0.8
	if touche_une(rect(c,z,w*0.9,d*0.96),bats):
		return 0.8
	var et := R.randi_range(3,5) if z.y>0.2 else R.randi_range(2,3)
	while et>0 and cache_une_rue(f,et):
		et -= 1
	if et < 1 or R.randf()<0.3:
		for k in 2:
			arbres.append([c+Vector2(R.randf_range(-2,2),R.randf_range(-2,2)),0.95,0.0])
		return w*0.8
	bats.append(f)
	batiment(c,z,w-0.05,d,et)
	return w

## Pose les lampadaires et les arbres le long des rues.
func border_rues() -> void:
	for i in routes.size():
		var r: PackedVector2Array = routes[i]
		var s := 2.0
		var n := 0
		while s < longueur(r):
			var q := au(r,s)
			var sur_eau := Geometry2D.is_point_in_polygon(q[0],ruban(riv,9))
			if loin(q[0],9.5) and absf(q[0].x)<62 and not sur_eau:
				for sg in [-1.0,1.0]:
					var o: Vector2 = Vector2(-q[1].y,q[1].x)*sg
					if n%3==1:
						lampe(q[0]+o*(DR+0.55))
					elif i in RUES_ARBRES and o.y<0.3:
						arbres.append([q[0]+o*(DR+0.75),0.68,0.15])
			n += 1
			s += 5.2

## Pose des parasols autour de la place, sauf sur les routes.
func placer_parasols() -> void:
	var angles := [58,68,112,122,205,232,242,310,322]
	for k in angles.size():
		var p := PLACE+Vector2.from_angle(deg_to_rad(angles[k]))*13.4
		if not touche_une(disque(p,2.4,10),rues_etroites):
			parasol(Vector3(p.x,0.16,p.y),C(["e8734f","2f8f86","e9b24c"][k%3]))

## Dit si un point est libre pour un arbre ou un buisson.
func place_libre(p: Vector2) -> bool:
	var rond := disque(p,1.3,8)
	if p.distance_to(PLACE)<=16 or touche(rond,riv_large):
		return false
	if touche_une(rond,rues_larges) or touche_une(rond,bats):
		return false
	return not arbres.any(func(a): return a[0].distance_to(p)<1.9)

## Remplit les endroits vides avec des arbres et des buissons fleuris.
func faire_jardins() -> void:
	for essai in 1500:
		var p := Vector2(R.randf_range(-64,64),R.randf_range(-62,62))
		if not place_libre(p):
			continue
		if R.randf()<0.7:
			arbres.append([p,R.randf_range(0.7,1.1),0.0])
			continue
		for k in 4:
			var ou := Vector3(p.x+R.randf_range(-.8,.8),0.3,p.y+R.randf_range(-.8,.8))
			var rayon := Vector3.ONE*R.randf_range(0.35,0.6)
			boule(st,ou,rayon,var_col(C(["7f9f58","d98a93","6f9658","e9c26a"][R.randi()%4])),8)

## Pose tous les arbres. Dans la liste, un arbre est [position, taille, hauteur du sol].
func planter_arbres(modeles: Array) -> void:
	for a in arbres:
		var k := R.randi()%5
		objet(a[0])
		pose(modeles[k],mat_arbre,Vector3(a[0].x,a[2],a[0].y),R.randf()*TAU,a[1]*1.15*R.randf_range(0.9,1.1))
	num = 0

## Pose l'eau de la rivière, avec de petites vagues.
func faire_eau() -> void:
	var bruit := FastNoiseLite.new()
	bruit.frequency = 0.012
	var vagues := NoiseTexture2D.new()
	vagues.noise = bruit
	vagues.seamless = true
	vagues.as_normal_map = true
	vagues.bump_strength = 5.0
	var matiere := StandardMaterial3D.new()
	matiere.albedo_color = C("37858f")
	matiere.roughness = 0.12
	matiere.metallic_specular = 0.7
	matiere.normal_enabled = true
	matiere.normal_texture = vagues
	matiere.normal_scale = 0.8
	matiere.uv1_scale = Vector3(16,10,1)
	var plan := PlaneMesh.new()
	plan.size = Vector2(190,75)
	var eau := MeshInstance3D.new()
	eau.mesh = plan
	eau.position = Vector3(0,-1.35,28)
	eau.material_override = matiere
	vp.add_child(eau)

## Prépare une image de rendu avec la même caméra et la même lumière partout.
func atelier(taille: Vector2i, hauteur: float, vise: Vector3, transparent: bool) -> void:
	vp = SubViewport.new()
	vp.size = taille
	vp.msaa_3d = Viewport.MSAA_4X
	vp.own_world_3d = true
	vp.transparent_bg = transparent
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	soleil = DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-44,-52,0)
	soleil.light_color = Color(1,0.89,0.73)
	soleil.light_energy = 1.75
	soleil.shadow_enabled = true
	soleil.light_angular_distance = 0.8
	soleil.directional_shadow_max_distance = 260
	soleil.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	vp.add_child(soleil)
	env = Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.sky = Sky.new()
	ciel = ProceduralSkyMaterial.new()
	ciel.sky_top_color = C("7fa9d6")
	ciel.sky_horizon_color = C("f3dcc4")
	ciel.ground_horizon_color = C("e6cdb2")
	ciel.ground_bottom_color = C("a89884")
	env.sky.sky_material = ciel
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 3.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.08
	var we := WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var ca := Camera3D.new()
	ca.projection = Camera3D.PROJECTION_ORTHOGONAL
	ca.size = hauteur
	ca.near = 1
	ca.far = 260
	var p := deg_to_rad(ANGLE)
	ca.position = vise + Vector3(0,sin(p),cos(p))*120
	ca.rotation.x = -p
	vp.add_child(ca)
	ca.current = true

## Enregistre l'image calculée.
func photo(nom: String, attente := 4) -> void:
	for i in attente:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png("res://brut/" + nom + ".png")

## Pose les trois maillages en cours, puis repart de zéro.
func poser() -> void:
	for m in [[st,mat_mur],[gl,mat_verre],[ea,mat_lampe],[vi,mat_vitre]]:
		var mesh: Mesh = m[0].commit()
		if mesh and mesh.get_surface_count() > 0:
			pose(mesh,m[1])
	st = nouveau()
	gl = nouveau()
	ea = nouveau()

## Fait une planche avec le même objet tourné : une case par angle.
## Les fabriques sont les poses de l'objet, une par groupe de lignes.
func planche(nom: String, fabriques: Array, colonnes: int, lignes: int, large: float, haut: float, ombre: bool) -> void:
	var p := deg_to_rad(ANGLE)
	atelier(Vector2i(int(large*colonnes*PIXELS*3), int(haut*lignes*PIXELS*3)), haut*lignes, Vector3.ZERO, true)
	var nb := colonnes*lignes/fabriques.size()
	for f in fabriques.size():
		st = nouveau()
		gl = nouveau()
		ea = nouveau()
		fabriques[f].call()
		for m in [[st.commit(),mat_mur],[gl.commit(),mat_verre],[ea.commit(),mat_lampe]]:
			if m[0] == null or m[0].get_surface_count() == 0:
				continue
			for i in nb:
				var n: int = f*nb + i
				var x := (n%colonnes - (colonnes-1)/2.0)*large
				var z := (n/colonnes - (lignes-1)/2.0)*haut/sin(p)
				var a := TAU*i/nb
				var o := MeshInstance3D.new()
				o.mesh = m[0]
				o.material_override = m[1]
				o.transform = repere(Vector2(x,z), Vector2(cos(a),sin(a)))
				vp.add_child(o)
	await photo(nom)
	if ombre:
		var sol := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = Vector2(400,400)
		sol.mesh = pm
		sol.material_override = StandardMaterial3D.new()
		sol.material_override.albedo_color = Color(0.4,0.4,0.4)
		for o in vp.get_children():
			if o is MeshInstance3D:
				o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		vp.add_child(sol)
		await photo(nom + "_ombre")
	vp.queue_free()

## Remplace le soleil par la lune et allume les lampadaires et les fenêtres.
func passer_la_nuit() -> void:
	soleil.light_color = C("9db8ff")
	soleil.light_energy = 0.3
	ciel.sky_top_color = C("1d2c5c")
	ciel.sky_horizon_color = C("3d4a7d")
	ciel.ground_horizon_color = C("2c3560")
	ciel.ground_bottom_color = C("1a2040")
	env.ambient_light_energy = 1.0
	mat_lampe.emission = Color(1,0.72,0.38)
	mat_lampe.emission_energy_multiplier = 1.6
	mat_vitre.emission_enabled = true
	mat_vitre.emission = Color(1,0.68,0.32)
	mat_vitre.emission_energy_multiplier = 0.9
	env.glow_intensity = 0.7
	for p in lampes:
		var l := OmniLight3D.new()
		l.position = p
		l.light_color = Color(1,0.74,0.45)
		l.light_energy = 2.6
		l.omni_range = 13.0
		l.omni_attenuation = 1.1
		vp.add_child(l)
	var fontaine := OmniLight3D.new()
	fontaine.position = Vector3(PLACE.x,3.2,PLACE.y)
	fontaine.light_color = C("7fe0ff")
	fontaine.light_energy = 2.2
	fontaine.omni_range = 6.0
	vp.add_child(fontaine)

## Calcule toutes les images puis quitte.
## Avec l'option --sans-planches, on refait seulement la ville.
func _ready() -> void:
	DirAccess.make_dir_absolute("res://brut")
	creer_matieres()
	if not "--sans-planches" in OS.get_cmdline_user_args():
		await faire_planches()
	atelier(Vector2i(2560,1600), HAUTEUR, VISE, false)
	construire()
	await photographier_ville()
	await photographier_numeros()
	ecrire_plan()
	print("Images prêtes, il faut lancer preparer_images.py")
	get_tree().quit()

## Crée les matières des murs, des vitres, des lampes et des arbres.
func creer_matieres() -> void:
	mat_mur = mat(0.85)
	mat_verre = mat(0.18,0.6)
	mat_vitre = mat(0.18,0.6)
	mat_lampe = mat(0.6)
	mat_lampe.emission_enabled = true
	mat_lampe.emission = Color(1,0.75,0.45)
	mat_lampe.emission_energy_multiplier = 0.35
	mat_arbre = mat(0.9,0.1)
	mat_arbre.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat_arbre.backlight_enabled = true
	mat_arbre.backlight = Color(0.25,0.3,0.1)

## Fait les planches de tout ce qui bouge. L'ombre est la même pour toutes les couleurs.
func faire_planches() -> void:
	for i in COULEURS_VOITURES.size():
		await planche("voiture%d" % i, [voiture.bind(C(COULEURS_VOITURES[i]))], 12, 6, 7.2, 6.0, i==0)
	for i in COULEURS_BATEAUX.size():
		await planche("bateau%d" % i, [bateau.bind(C(COULEURS_BATEAUX[i]))], 12, 6, 10.0, 8.0, i==0)
	await planche("barriere", [barriere], 12, 6, 9.0, 7.2, true)
	for i in TENUES.size():
		var g: Array = TENUES[i]
		var poses := []
		for k in 4:
			poses.append(pieton.bind(C(g[0]),C(g[1]),C(g[2]),C(g[3]),sin(k*PI/2)*0.55))
		await planche("pieton%d" % i, poses, 8, 4, 2.4, 3.0, i==0)

## Prend la ville en photo : le jour, sans les ombres, puis la nuit.
func photographier_ville() -> void:
	env.ssao_enabled = true
	env.ssao_radius = 1.6
	env.ssao_intensity = 2.2
	env.ssao_light_affect = 0.15
	env.glow_enabled = true
	env.glow_intensity = 0.25
	await photo("ville", 40)
	soleil.shadow_enabled = false
	await photo("ville_sans_ombre")
	soleil.shadow_enabled = true
	passer_la_nuit()
	await photo("ville_nuit", 20)

## Refait la photo avec une couleur par objet. Elle sert à savoir quel objet est sur chaque pixel.
func photographier_numeros() -> void:
	var shader := Shader.new()
	shader.code = CODE_NUMEROS
	var matiere := ShaderMaterial.new()
	matiere.shader = shader
	vp.msaa_3d = Viewport.MSAA_DISABLED
	env.ssao_enabled = false
	env.glow_enabled = false
	env.adjustment_enabled = false
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	for o in vp.get_children():
		if o is MeshInstance3D:
			o.material_override = matiere
			if o.has_meta("numero"):
				o.set_instance_shader_parameter("arbre", float(o.get_meta("numero")))
	await photo("numeros")

## Transforme une ligne en liste de paires [x, z] pour le fichier JSON.
func en_paires(ligne: PackedVector2Array) -> Array:
	var liste := []
	for p in ligne:
		liste.append([snappedf(p.x,0.001), snappedf(p.y,0.001)])
	return liste

## Enregistre la position des rues, des feux et des objets pour la simulation.
func ecrire_plan() -> void:
	var plan := {
		"rues": routes.map(en_paires),
		"riviere": en_paires(riv),
		"carrefours": croix.map(func(p): return [p.x,p.y]),
		"place": [PLACE.x,PLACE.y],
		"feux": feux,
		"passages": passages,
		"horloge": HORLOGE,
		"objets": objets,
		"camera": {"x": VISE.x, "z": VISE.z, "hauteur": HAUTEUR, "angle": ANGLE}
	}
	var f := FileAccess.open("res://brut/plan.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(plan))
	f.close()
