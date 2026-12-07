import pygame
import math
import random
import time
import sys
# from typing import tuple

from constants import *
from math import sin, cos


G = 1000
"""MAX_ZOOM_RATE = 10
MIN_RADIUS_RATE = 1
DT = 0.1
"""

FOCAL_LENGTH = 300  # Perspektif için odak uzunluğu


class Body:
    def __init__(self, mass: float, x: float, y: float, z: float, radius: float, color = (200, 200, 200), trail_b=False, asset=None):
        self.mass = mass
        self.position = pygame.Vector3(x, y, z)
        self.velocity = pygame.Vector3(0, 0, 0)
        self.force = pygame.Vector3(0, 0, 0)
        self.radius = radius
        self.color = color
        
        self.asset = asset

        self.angle_vel = 0
        self.linear_vel = 0
        self.angle = math.radians(0)

        self.potential_enegy = 0
        
        self.have_trail = trail_b
        self.trail = []  # Yörünge izleri için liste
    
    def apply_force(self, force: pygame.Vector2):
        self.force += force

    def resulant_value(self, v):
        return math.sqrt(v.x**2 + v.y**2)
    
    def kinetic_energy(self):
        return 1 * self.mass * self.velocity.length() ** 2
    
    def update(self):
        if self.have_trail:
            self.trail.append(self.position.copy())
            if len(self.trail) > 20:  # Maksimum iz uzunluğu
                self.trail.pop(0)

        self.velocity += self.force / self.mass * DT
        self.position += self.velocity * DT
        self.force = pygame.Vector3(0, 0, 0)  # Kuvveti sıfırla


class Simulation:
    def __init__(self, surface):
        self.surface = surface
        self.bodies: list[Body] = []

        self.total_kinetic_energy = 0
        self.total_potential_energy = 0
        self.total_energy = 0

        self.ref_vector = pygame.Vector3(1, 0, 0)  # (1, 0)
        
        self.small = 0.2
        self.big = 0.5
    

    def add_body(self, mass, pos, r, color, trail_b=False, asset=None):
        self.bodies.append(
            Body(mass, pos[0], pos[1], pos[2], r, color, trail_b, asset)
        )
    

    def add_bodies(self):
        """self.add_body(PLANETS_INFO["SUN"]["mass"], (0, 0, 0), PLANETS_INFO["SUN"]["radius"], PLANETS_INFO["SUN"]["color"])
        
        r_angle = math.radians(random.randint(0, 360))
        r_x = PLANETS_INFO["EARTH"]["distance"] * math.cos(r_angle)# + self.bodies[0].position.x
        r_y = PLANETS_INFO["EARTH"]["distance"] * math.sin(r_angle)# + self.bodies[0].position.y
        
        print(r_x, r_y)

        self.add_body(PLANETS_INFO["EARTH"]["mass"], (100, 10, -100), PLANETS_INFO["EARTH"]["radius"], PLANETS_INFO["EARTH"]["color"])
        
        r_angle = math.radians(random.randint(0, 360))
        r_x = PLANETS_INFO["MOON"]["distance"] * math.cos(r_angle)# + self.bodies[1].position.x
        r_y = PLANETS_INFO["MOON"]["distance"] * math.sin(r_angle)# + self.bodies[1].position.y
        
        # self.add_body(PLANETS_INFO["MOON"]["mass"], (150, 120), PLANETS_INFO["MOON"]["radius"], PLANETS_INFO["MOON"]["color"])"""
        
        for _ in range(60):
            r_color = (random.randint(10, 25) * 10,
                random.randint(10, 25) * 10,
                random.randint(10, 25) * 10)
            self.add_body(random.randint(10, 100), (random.randint(-WIDTH//2 -700, WIDTH//2 + 700), random.randint(-HEIGHT//2 - 700, HEIGHT//2 + 700), random.randint(200, 1400)), 10, (r_color), True)  # m -> (5*10**5, 1*10**10) | color -> (255, 255, 255)

        self.add_body(100000, (0, 0, 900), 50, (255, 70, 255), asset=blank_image)  # earth_image

 
    def calculate_force(self, b1: Body, b2: Body):
        # İki cisim arasındaki kuvveti hesapla
        return (G * b1.mass * b2.mass) * (b2.position - b1.position) / (max((b2.position - b1.position).length(), (b1.radius + b2.radius)) ** 3)


    def calculations(self):
        for body_i, body1 in enumerate(self.bodies):
            for body2 in self.bodies[body_i+1:]:
                force_2to1 = self.calculate_force(body1, body2)
                force_1to2 = -force_2to1  # self.calculate_force(body2, body1)  # +6 FPS
                
                # print(force_1to2, force_2to1, -force_1to2)

                # body1.apply_force(force_2to1)
                # body2.apply_force(force_1to2)

                body1.velocity += force_2to1 / body1.mass * DT
                body2.velocity += force_1to2 / body2.mass * DT


    def calculate_total_energy(self):
        self.total_kinetic_energy = sum(
            self.calculate_kinetic_energy(self.bodies[i], self.bodies[j])
            for i in range(len(self.bodies)) for j in range(i+1, len(self.bodies))
        )
        self.total_potential_energy = sum(
            self.calculate_potential_energy(self.bodies[i], self.bodies[j])
            for i in range(len(self.bodies)) for j in range(i+1, len(self.bodies))
        )
        self.total_energy = self.total_kinetic_energy + self.total_potential_energy
    

    def calculate_distance(self, b1: Body, b2: Body):
        return max(b2.position.distance_to(b1.position), (b1.radius + b2.radius))  # Sıfıra bölme hatası


    def calculate_potential_energy(self, b1: Body, b2: Body):
        return -G * b1.mass * b2.mass / self.calculate_distance(b1, b2)


    def calculate_kinetic_energy(self, b1: Body, b2: Body):
        return 0.5 * G * b1.mass * b2.mass / self.calculate_distance(b1, b2)


    def draw_bodies(self, asset:bool=False):
        # Kameranın sağı ve yukarısı vektörleri
        right = camera_direction.cross(pygame.Vector3(0, 1, 0)).normalize()
        up = right.cross(camera_direction).normalize()
        
        sorted_bodies = sorted(self.bodies, key=lambda body: body.position.dot(camera_direction), reverse=True)
        for body in sorted_bodies:
            rel_pos = body.position - camera_pos

            # Perspektif projeksiyonu
            z_depth = rel_pos.dot(camera_direction)  # Kameranın yönü ile mesafe
            if z_depth <= 0:  # Kameranın arkasındaki cisimleri çizme
                continue

            scale = FOCAL_LENGTH / z_depth

            # x ve y projeksiyonu
            x_2d = SCREEN_W / 2 + rel_pos.dot(right) * scale
            y_2d = SCREEN_H / 2 - rel_pos.dot(up) * scale
            radius_2d = min(max(body.radius * scale, MIN_RADIUS_RATE), max(SCREEN_W, SCREEN_H)//2)

            # Ekran sınırları içinde mi kontrol et
            if -radius_2d <= x_2d <= SCREEN_W + radius_2d and -radius_2d <= y_2d <= SCREEN_H + radius_2d:
                alpha = min(255, max(50, 255 * (FOCAL_LENGTH / (z_depth + FOCAL_LENGTH)))) # Renk opaklığını mesafeye göre ayarla (opsiyonel)
                color = (body.color[0], body.color[1], body.color[2], alpha)  # Alpha şu an Pygame'de desteklenmiyor, ama surface ile yapılabilir
                
                # Asset'leri çiz (örneğin, Dünya veya Ay resimleri)
                if asset:
                    if not isinstance(body.asset, type(None)):
                        image_length = max(radius_2d * 3.5, MIN_RADIUS_RATE * 3.5)
                        image1 = pygame.transform.scale(body.asset, (image_length, image_length))
                        image1 = pygame.transform.rotate(image1, body.angle)
                        image_rect = image1.get_rect(center=(x_2d, y_2d))
                        self.surface.blit(image1, image_rect)
                else:
                    pygame.draw.circle(self.surface, color, (int(x_2d), int(y_2d)), int(radius_2d))
                
            if trail_drawing:
                for i, old_pos in enumerate((body.trail)):  # reversed
                    rel_pos = old_pos - camera_pos
                    z_depth = rel_pos.dot(camera_direction)
                    if z_depth > 0:
                        scale = FOCAL_LENGTH / z_depth

                        x_trail = SCREEN_W / 2 + rel_pos.dot(right) * scale
                        y_trail = SCREEN_H / 2 - rel_pos.dot(up) * scale
                        radius_trail = max(body.radius * scale * ((i+1)/len(body.trail)), 0.5)
                        color_trail = (body.color[0] - i*5, body.color[1] - i*5, body.color[2] - i*5)
                        pygame.draw.circle(self.surface, color_trail, (int(x_trail), int(y_trail)), int(radius_trail))
            else:
                if isinstance(body.asset, type(None)):
                    pygame.draw.circle(self.surface, color, (int(x_2d), int(y_2d)), int(radius_2d))            

        if timer_body > 0:
            mouse_pos = pygame.mouse.get_pos()
            diffrence = min(time.time() - timer_body, 2.5)
            pygame.draw.circle(self.surface, (255, 255, 255), mouse_pos, (diffrence * 8))


    def write_texts(self):
        self.surface.blit(
            font.render(
                f"Kinetic Energy:{self.total_kinetic_energy:e}", True, pygame.Color("darkgrey")), (5, 5))
        
        self.surface.blit(
            font.render(
                f"Potential Energy:{self.total_potential_energy:e}", True, pygame.Color("darkgrey")), (5, 25))
        
        self.surface.blit(
            font.render(
                f"Total Energy:{self.total_energy:5}", True, pygame.Color("darkgrey")), (5, 45))
        
        
        self.surface.blit(
            font.render(
                f"FPS:{round(clock.get_fps(), 1)}", True, pygame.Color("darkgrey")), (5, 85))  # (SCREEN_W - 55, 5)
        
        self.surface.blit(
            font.render(
                f"particle numbers:{len(self.bodies)}", True, pygame.Color("darkgrey")), (5, 105))
        
        self.surface.blit(
            font.render(
                f"Trail Drawing:{trail_drawing} (1)", True, pygame.Color("darkgrey")), (5, 125))
        
        self.surface.blit(
            font.render(
                f"Asset Drawing:{asset_drawing} (2)", True, pygame.Color("darkgrey")), (5, 145))
                
        
        c_mouse_pos = get_c_mouse_pos()
        self.surface.blit(
            font.render(
                f"r_x:{camera_direction.x:.2} r_y:{camera_direction.y:.2} r_z:{camera_direction.z:.2}", True, pygame.Color("darkgrey")), (5, SCREEN_H - 60))
        
        self.surface.blit(
            font.render(
                f"Zoom:{1:.1e}", True, pygame.Color("darkgrey")), (5, SCREEN_H - 40))  # camera_zoom
        
        self.surface.blit(
            font.render(
                f"x:{int(camera_pos[0])} y:{int(camera_pos[1])} z:{int(camera_pos[2])}", True, pygame.Color("darkgrey")), (5, SCREEN_H - 20))


def matrix_rotate(m_angle):
    Rx = [
        [1, 0, 0],
        [0, cos(m_angle), -sin(m_angle)],
        [0, sin(m_angle), cos(m_angle)]]
    Ry = [
        [cos(m_angle), 0, sin(m_angle)],
        [0, 1, 0],
        [-sin(m_angle), 0, cos(m_angle)]]
    Rz = [
        [cos(m_angle), -sin(m_angle), 0],
        [sin(m_angle), cos(m_angle), 0],
        [0, 0, 1]]
    return Rx, Ry, Rz


def rotate_camera(yaw, pitch):
    global camera_direction

    yaw_matrix = [
        [cos(yaw), -sin(yaw), 0],
        [sin(yaw), cos(yaw), 0],
        [0, 0, 1]
    ]
    # Pitch için x ekseni etrafında dön
    pitch_matrix = [
        [1, 0, 0],
        [0, cos(pitch), -sin(pitch)],
        [0, sin(pitch), cos(pitch)]
    ]

    # Yeni yön vektörünü hesapla: önce yaw, sonra pitch uygula
    temp_direction = pygame.Vector3(
        yaw_matrix[0][0] * camera_direction.x + yaw_matrix[0][1] * camera_direction.y + yaw_matrix[0][2] * camera_direction.z,
        yaw_matrix[1][0] * camera_direction.x + yaw_matrix[1][1] * camera_direction.y + yaw_matrix[1][2] * camera_direction.z,
        yaw_matrix[2][0] * camera_direction.x + yaw_matrix[2][1] * camera_direction.y + yaw_matrix[2][2] * camera_direction.z
    )
    camera_direction = pygame.Vector3(
        pitch_matrix[0][0] * temp_direction.x + pitch_matrix[0][1] * temp_direction.y + pitch_matrix[0][2] * temp_direction.z,
        pitch_matrix[1][0] * temp_direction.x + pitch_matrix[1][1] * temp_direction.y + pitch_matrix[1][2] * temp_direction.z,
        pitch_matrix[2][0] * temp_direction.x + pitch_matrix[2][1] * temp_direction.y + pitch_matrix[2][2] * temp_direction.z
    )
    camera_direction.normalize_ip()


def v3tov2(vec):
    return pygame.Vector2(vec.x, vec.y)


def surface_co2normal_co(coor):
    return pygame.Vector2(coor[0] - SCREEN_W/2, -(coor[1] - SCREEN_H/2))


def get_c_mouse_pos():
    return surface_co2normal_co(pygame.mouse.get_pos()) / 1 + v3tov2(camera_pos)  # camera_zoom
    
    
camera_direction = pygame.Vector3(0, 0, 1)  # Kameranın bakış yönü (z eksenine doğru)


def main():
    global SCREEN_W, SCREEN_H, font, earth_image, moon_image, blank_image, timer_body, camera_pos, clock, trail_drawing, asset_drawing

    SCREEN_W = WIDTH
    SCREEN_H = HEIGHT

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE )  # and pygame.FULLSCREEN
    pygame.display.set_caption("N-Body Simulation")

    font = pygame.font.Font(None, 18)
    earth_image = pygame.image.load("dunya.png")
    moon_image = pygame.image.load("moon.png")
    blank_image = pygame.image.load("blank_p.png")

    clock = pygame.time.Clock()
    timer_body = 0
    
    # Mouse kontrolü için ayarlar
    pygame.mouse.set_visible(False)  # İmleci gizle
    pygame.event.set_grab(True)      # Mouse'u pencereye kilitle
    pygame.mouse.set_pos((SCREEN_W // 2, SCREEN_H // 2))  # İmleci ortala

    trail_drawing = True  # Yörünge izlerini çizme
    asset_drawing = True  # Asset'leri çizme
    

    camera_pos = pygame.Vector3(0, 0, 0)
    pitch_angle = 0  # Dikey açı (pitch) takibi için
    camera_move = False
    camera_rotate = False
    last_mouse_pos = None
    last_mouse_pos2 = None

    simulation = Simulation(screen)
    simulation.add_bodies()

    MOUSE_SENSITIVITY = 0.3  # Mouse hassasiyeti
    MAX_PITCH = math.radians(89)  # Pitch açısını -89° ile +89° arasında sınırla

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.VIDEORESIZE:
                # There's some code to add back window content here.
                SCREEN_W, SCREEN_H = event.w, event.h
                surface = pygame.display.set_mode((SCREEN_W, SCREEN_H),
                                                pygame.RESIZABLE)
                pygame.mouse.set_pos((SCREEN_W // 2, SCREEN_H // 2))
                #camera_pos = pygame.Vector3(0, 0, 0)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    timer_body = time.time()
                elif event.button == 2:  # Orta tuş
                    pass
                
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    mouse_pos = get_c_mouse_pos()  # pygame.mouse.get_pos() + v3tov2(camera_pos) #- pygame.Vector2(SCREEN_W, SCREEN_H)
                    mouse_pos3 = pygame.Vector3(mouse_pos.x, mouse_pos.y, 0)
                    diffrence = min(time.time() - timer_body, 2.5)
                    simulation.add_body(diffrence * 120, mouse_pos3, diffrence * 8, (255, 255, 255), True)
                    timer_body = 0
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:  # ESC ile mouse kilidini aç/kapat
                    pygame.event.set_grab(not pygame.event.get_grab())
                    pygame.mouse.set_visible(not pygame.mouse.get_visible())
                elif event.key == pygame.K_1:  # 1 tuşu ile yörünge izlerini aç/kapat
                    trail_drawing = not trail_drawing
                elif event.key == pygame.K_2:  # 2 tuşu ile asset'leri aç/kapat
                    asset_drawing = not asset_drawing
                elif event.key == pygame.K_F11:
                    # F11 ile tam ekran moduna geç
                    if screen.get_flags() & pygame.FULLSCREEN:
                        pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE)
                        
                    else:
                        pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.FULLSCREEN)
        
        # Mouse hareketini al
        mouse_dx, mouse_dy = pygame.mouse.get_rel()
        yaw = -mouse_dx * MOUSE_SENSITIVITY * math.radians(1)   # Yatay rotasyon
        pitch = mouse_dy * MOUSE_SENSITIVITY * math.radians(1)  # Dikey rotasyon

        # Pitch açısını sınırla (-89° ile +89° arası)
        pitch_angle += pitch
        pitch_angle = max(-MAX_PITCH, min(MAX_PITCH, pitch_angle))

        # Kamerayı döndür
        rotate_camera(yaw, pitch)

        # İmleci her karede ortala
        if pygame.event.get_grab():
            pygame.mouse.set_pos((SCREEN_W // 2, SCREEN_H // 2))
                        
        # Klavye kontrolleri
        keys = pygame.key.get_pressed()
        right = camera_direction.cross(pygame.Vector3(0, 1, 0)).normalize()  # Kameranın sağ vektörü
        up = right.cross(camera_direction).normalize()  # Kameranın yukarı vektörü
        if keys[pygame.K_w]:  # İleri
            camera_pos += camera_direction * 5
        if keys[pygame.K_s]:  # Geri
            camera_pos -= camera_direction * 5
        if keys[pygame.K_a]:  # Sola
            camera_pos -= right * 5
        if keys[pygame.K_d]:  # Sağa
            camera_pos += right * 5
        if keys[pygame.K_SPACE]:  # Yukarı
            camera_pos += up * 5
        if keys[pygame.K_LCTRL]:  # Aşağı
            camera_pos -= up * 5

        """if keys[pygame.K_1]:
            trail_drawing = not trail_drawing
        if keys[pygame.K_2]:
            asset_drawing = not asset_drawing"""

        screen.fill(BACKGROUND_COLOR)

        simulation.calculations()
        # simulation.calculate_total_energy()  # -25 fps

        for body in simulation.bodies:
            body.update()

        simulation.draw_bodies(asset_drawing)
        simulation.write_texts()

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()

