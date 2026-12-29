import math
import sys
import os

# sys.argv.append("--terminal")

class Engine:
    # Version de réduction : 1 affiche directement les pixels, 2 les regroupe sur
    # une surface deux fois plus petite puis les agrandit pour accélérer l'affichage.
    def __init__(self,size=None,width=None,height=None):
        if size is None:
            self.SIZE = 2
            if "-s" in sys.argv:
                f = sys.argv.index("-s")
                if sys.argv[f+1].isdigit():
                    self.SIZE = int(sys.argv[f+1])
        else:
            self.SIZE = size

        # Dimensions de l'écran, exprimées dans l'espace de rendu.
        if width is None:
            self.WIDTH = 1024//self.SIZE
        else:
            self.WIDTH = width
        if height is None:
            self.HEIGHT = 768//self.SIZE
        else:
            self.HEIGHT = height
        if width is None and height is None and "--terminal" in sys.argv:
            self.WIDTH = os.get_terminal_size().columns-1
            self.HEIGHT = os.get_terminal_size().lines-4

        # Coordinates are screen-sized, so place the camera one viewport away.
        # self.camera_distance = max(self.WIDTH,self.HEIGHT)

        # Chaque pixel contient sa couleur et la profondeur z utilisée pour éviter
        # qu'un objet plus éloigné écrase un objet déjà affiché devant lui.
        self.screen: list[list[tuple[str, float]]] = [[("#FFFFFF",0) for i in range(self.WIDTH)] for j in range(self.HEIGHT)]

        # Transformations globales cumulées par les fonctions translate() et rotate().
        self.transform:list[float] = [0,0,0]
        self.rotation:list[float] = [0,0,0]
        self.rgb_surface = None
        self.rgb_pixels = None
        # Conversion directe des couleurs HTML vers les valeurs RGB attendues par Pygame.
        self.rgb_cache = {
            "#FF0000": (255, 0, 0),
            "#00FF00": (0, 255, 0),
            "#0000FF": (0, 0, 255),
            "#FFFFFF": (255, 255, 255),
        }

        self.colors:dict[str,str] = {
            "#FF0000": "\033[41m \033[0m",
            "#00FF00": "\033[42m \033[0m",
            "#0000FF": "\033[44m \033[0m",
            "#FFFFFF": " "
        }
    def clear_screen(self):
        """Remet tous les pixels à leur couleur et à leur profondeur initiales."""
        if ("--terminal" in sys.argv):
            print("\033[H\033[2J")
        for line in self.screen:
            line[:] = [("#FFFFFF",0)]*self.WIDTH

    def line_empty(self,line:list[tuple[str,float]]):
        return all(item[0] == "#FFFFFF" for item in line)

    def print_screen(self):
        """Affiche le buffer soit comme du texte ANSI, soit comme une image Pygame."""
        if "--terminal" in sys.argv:
            screen = self.screen.copy()
            for line in screen:
                for i,(color,z) in enumerate(line):
                    line[i] = (self.colors[color],z)
                if self.line_empty(line):
                    print(" "*self.WIDTH+"|")
                else:
                    print("".join(list(zip(*line))[0])+"|")
            print("-"*self.WIDTH+"+")
        else:
            # Crée les ressources Pygame seulement quand elles changent de taille.
            if self.rgb_surface is None or self.rgb_surface.get_size() != (self.WIDTH, self.HEIGHT):
                self.rgb_surface = pygame.Surface((self.WIDTH, self.HEIGHT))
            if self.rgb_pixels is None:
                self.rgb_pixels = pygame.surfarray.pixels3d(self.rgb_surface)
            self.rgb_pixels[:] = self.rgb_cache["#FFFFFF"]

            # Regroupe les pixels consécutifs de même couleur sur chaque ligne.
            for y,line in enumerate(self.screen):
                x = 0
                while x < self.WIDTH:
                    color = line[x][0]
                    if color == "#FFFFFF":
                        x += 1
                        continue

                    end = x + 1
                    while end < self.WIDTH and line[end][0] == color:
                        end += 1
                    self.rgb_pixels[x:end,y] = self.rgb_cache[color]
                    x = end

            if self.SIZE == 1:
                # Le tableau est libéré avant le prochain appel pour éviter un verrouillage mémoire.
                self.rgb_pixels = None
                SCREEN.blit(self.rgb_surface, (0, 0))
            else:
                self.rgb_pixels = None
                pygame.transform.scale(self.rgb_surface, (self.WIDTH*self.SIZE, self.HEIGHT*self.SIZE), SCREEN)

    def clearmat(self):
        """Annule toute transformation accumulée."""
        self.transform[:] = [0,0,0]
        self.rotation[:] = [0,0,0]

    def translate(self,x:float,y:float,z:float):
        """Ajoute un déplacement à la matrice de transformation simplifiée."""
        self.transform[0] += x
        self.transform[1] += y
        self.transform[2] += z

    def rotate(self,x:float=0,y:float=0,z:float=0):
        """Accumule une rotation Euler en radians."""
        self.rotation[0] += x
        self.rotation[1] += y
        self.rotation[2] += z

    def transform_point(self,point:list[float]) -> list[float]:
        """Applique les rotations puis la translation à un point."""
        x,y,z = point

        cos_x = math.cos(self.rotation[0])
        sin_x = math.sin(self.rotation[0])
        y,z = y*cos_x-z*sin_x, y*sin_x+z*cos_x

        cos_y = math.cos(self.rotation[1])
        sin_y = math.sin(self.rotation[1])
        x,z = x*cos_y+z*sin_y, -x*sin_y+z*cos_y

        cos_z = math.cos(self.rotation[2])
        sin_z = math.sin(self.rotation[2])
        x,y = x*cos_z-y*sin_z, x*sin_z+y*cos_z

        x += self.transform[0]
        y += self.transform[1]
        z += self.transform[2]

        return [x, y, z]

    def draw_triangle(self,pt0:list[float],
            pt1:list[float],
            pt2:list[float],
            char:str,dbl:bool=False):
        """
        Dessine un triangle par rasterisation.

        Les sommets sont transformés, projetés en 2D puis parcourus dans leur
        rectangle englobant. Les équations des trois arêtes déterminent si un
        pixel est à l'intérieur du triangle. dbl permet aussi le sens inverse.
        """
        vertices = [self.transform_point(point) for point in (pt0,pt1,pt2)]
        # near_plane = -self.camera_distance+1e-6
        near_plane = +1e-6
        clipped_vertices = []

        for current, following in zip(vertices, vertices[1:] + vertices[:1]):
            current_inside = current[2] >= near_plane
            following_inside = following[2] >= near_plane

            if current_inside != following_inside:
                ratio = (near_plane-current[2])/(following[2]-current[2])
                clipped_vertices.append([
                    current[axis]+ratio*(following[axis]-current[axis])
                    for axis in range(3)
                ])
            if following_inside:
                clipped_vertices.append(following)

        for index in range(1,len(clipped_vertices)-1):
            self._rasterize_triangle(
                clipped_vertices[0],clipped_vertices[index],
                clipped_vertices[index+1],char,dbl
            )

    def _rasterize_triangle(self,pt0:list[float],pt1:list[float],pt2:list[float],
            char:str,dbl:bool):
        pt0,pt1,pt2 = pt0.copy(),pt1.copy(),pt2.copy()
        for point in (pt0,pt1,pt2):
            # depth = self.camera_distance+point[2]
            # point[0] = -point[0]*self.camera_distance/depth
            # point[1] = -point[1]*self.camera_distance/depth
            depth = point[2]
            point[0] = -point[0]/depth
            point[1] = -point[1]/depth

        minx = int(min(list(zip(pt0,pt1,pt2))[0]))
        miny = int(min(list(zip(pt0,pt1,pt2))[1]))

        maxx = int(max(list(zip(pt0,pt1,pt2))[0]))
        maxy = int(max(list(zip(pt0,pt1,pt2))[1]))

        if minx < -self.WIDTH//2:
            minx = -self.WIDTH//2
        if miny < -self.HEIGHT//2:
            miny = -self.HEIGHT//2
        if maxx >= self.WIDTH//2:
            maxx = self.WIDTH//2-1
        if maxy >= self.HEIGHT//2:
            maxy = self.HEIGHT//2-1

        ax0, ay0 = pt0[0], pt0[1]
        bx0, by0 = pt1[0], pt1[1]
        cx0, cy0 = pt2[0], pt2[1]

        edge0_a = by0 - ay0
        edge0_b = ax0 - bx0
        edge0_c = ay0 * bx0 - ax0 * by0

        edge1_a = cy0 - by0
        edge1_b = bx0 - cx0
        edge1_c = by0 * cx0 - bx0 * cy0

        edge2_a = ay0 - cy0
        edge2_b = cx0 - ax0
        edge2_c = cy0 * ax0 - cx0 * ay0

        denominator = (pt1[1]-pt2[1])*(pt0[0]-pt2[0])+(pt2[0]-pt1[0])*(pt0[1]-pt2[1])
        if denominator == 0:
            return

        w0_a = pt1[1]-pt2[1]
        w0_b = pt2[0]-pt1[0]
        w0_c = -(w0_a*pt2[0]+w0_b*pt2[1])

        w1_a = pt2[1]-pt0[1]
        w1_b = pt0[0]-pt2[0]
        w1_c = -(w1_a*pt2[0]+w1_b*pt2[1])

        z0, z1, z2 = pt0[2], pt1[2], pt2[2]
        dz0 = z0-z2
        dz1 = z1-z2
        z_a = (dz0*w0_a+dz1*w1_a)/denominator
        z_b = (dz0*w0_b+dz1*w1_b)/denominator
        z_c = z2+(dz0*w0_c+dz1*w1_c)/denominator

        for y in range(miny,maxy+1):
            edge0 = edge0_a*minx+edge0_b*y+edge0_c
            edge1 = edge1_a*minx+edge1_b*y+edge1_c
            edge2 = edge2_a*minx+edge2_b*y+edge2_c
            z = z_a*minx+z_b*y+z_c

            for x in range(minx,maxx+1):
                inside_positive = edge0 >= 0 and edge1 >= 0 and edge2 >= 0
                inside_negative = dbl and edge0 <= 0 and edge1 <= 0 and edge2 <= 0

                if inside_positive or inside_negative:
                    dx = int(x+self.WIDTH/2)
                    dy = int(y+self.HEIGHT/2)

                    if 0<=dx<self.WIDTH and 0<=dy<self.HEIGHT and (z<=self.screen[dy][dx][1] or self.screen[dy][dx][1] == 0):
                        self.screen[dy][dx] = (char,z)

                edge0 += edge0_a
                edge1 += edge1_a
                edge2 += edge2_a
                z += z_a

if __name__ == "__main__":

    engine = Engine(1)

    def render():
        engine.clear_screen()
        engine.draw_triangle([-engine.WIDTH//2,0,2],[0,engine.HEIGHT//2,2],[engine.WIDTH//2,0,2],"#FF0000",True)
        engine.draw_triangle([0,0,1],[-engine.WIDTH//2,0,2],[engine.WIDTH//2,0,2],"#00FF00",True)
        engine.draw_triangle([0,0,1],[0,engine.HEIGHT//2,2],[engine.WIDTH//2,0,2],"#0000FF",True)


        # engine.draw_triangle([engine.WIDTH//6,engine.HEIGHT//6,1],[-engine.WIDTH//6,engine.HEIGHT//6,1.5],[-engine.WIDTH//6,-engine.HEIGHT//6,1.5],"#FF0000",True)
        # engine.draw_triangle([-engine.WIDTH//6,-engine.HEIGHT//6,1.5],[engine.WIDTH//6,-engine.HEIGHT//6,1],[engine.WIDTH//6,engine.HEIGHT//6,1],"#FF0000",True)

        # engine.draw_triangle([engine.WIDTH//6,engine.HEIGHT//6,1.5],[-engine.WIDTH//6,engine.HEIGHT//6,1],[-engine.WIDTH//6,-engine.HEIGHT//6,1],"#0000FF",True)
        # engine.draw_triangle([-engine.WIDTH//6,-engine.HEIGHT//6,1],[engine.WIDTH//6,-engine.HEIGHT//6,1.5],[engine.WIDTH//6,engine.HEIGHT//6,1.5],"#0000FF",True)

        # print(screen)
        engine.print_screen()

    if "--terminal" in sys.argv:
        state = ""

        rep = ""
        while rep != "stop":
            rep = input()
            state = rep if rep else state
            if state == "z":
                engine.translate(0,1,0)
            elif state == "s":
                engine.translate(0,-1,0)
            elif state == "q":
                engine.translate(1,0,0)
            elif state == "d":
                engine.translate(-1,0,0)
            elif state == "r":
                engine.rotate(z=math.pi/36)
            elif state == "f":
                engine.rotate(z=-math.pi/36)
            render()
        # print(transform)
        # print(screen)
    else:
        import pygame
        import pygame.surfarray
        pygame.init()

        SCREEN = pygame.display.set_mode((engine.WIDTH*engine.SIZE,engine.HEIGHT*engine.SIZE))

        clock = pygame.time.Clock()

        lastTrans = 0
        lastTick = 0
        tick = 1

        direction = [0,0,0]
        rotation_direction = [0,0,0]
        rotation_step = math.pi/36
        rotation_keys = {
            pygame.K_a: (0,0,-rotation_step),
            pygame.K_e: (0,0,rotation_step),
            pygame.K_r: (rotation_step,0,0),
            pygame.K_f: (-rotation_step,0,0),
            pygame.K_t: (0,rotation_step,0),
            pygame.K_g: (0,-rotation_step,0),
        }

        font = pygame.font.SysFont("Arial",24)
        surf = pygame.Surface((0,0))

        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_z:
                        direction = [0,4/engine.SIZE,0]
                    elif e.key == pygame.K_s:
                        direction = [0,-4/engine.SIZE,0]
                    elif e.key == pygame.K_q:
                        direction = [4/engine.SIZE,0,0]
                    elif e.key == pygame.K_d:
                        direction = [-4/engine.SIZE,0,0]
                    elif e.key == pygame.K_RETURN:
                        direction = [0,0,4/engine.SIZE/10]
                    elif e.key == pygame.K_BACKSPACE:
                        direction = [0,0,-4/engine.SIZE/10]
                    elif e.key == pygame.K_DELETE:
                        engine.clearmat()
                    elif e.key in rotation_keys:
                        rotation_direction = list(rotation_keys[e.key])
                        engine.rotate(*rotation_direction)
                        lastTrans = pygame.time.get_ticks()

                elif e.type == pygame.KEYUP:
                    if e.key in (pygame.K_z,pygame.K_s,pygame.K_q,pygame.K_d,pygame.K_RETURN):
                        direction = [0,0,0]
                    if e.key in rotation_keys:
                        rotation_direction = [0,0,0]

            if pygame.time.get_ticks() - lastTrans > 25:
                engine.translate(*direction)
                engine.rotate(*rotation_direction)
                lastTrans = pygame.time.get_ticks()
            

            SCREEN.fill("white")
            render()

            if pygame.time.get_ticks() - lastTick > 250:
                # print(1/(tick/1000))
                lastTick = pygame.time.get_ticks()
                surf = font.render(str(int(1/(tick/1000))),True,"#000000")

            SCREEN.blit(surf,(10,10))

            pygame.display.flip()

            tick=clock.tick(60)
