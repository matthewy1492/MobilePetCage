
import pygame
import sys
import math
import time

#useful functions
def constrain(value, minBar, maxBar):
    constrained = max(min(value, maxBar), minBar)
    return constrained

def normalize(angle):
    normalAngle = (angle + 180)%360 - 180
    return normalAngle

def mm_to_pixel(mm):
    pixel = mm * 0.5
    return pixel

def sim_to_screen(x, y, heading):
    xIsList = isinstance(x, list)
    yIsList = isinstance(y, list)
    headingIsList = isinstance(heading, list)

    xList = x if xIsList else [x]
    yList = y if yIsList else [y]
    headingList = heading if headingIsList else [heading]

    screenX = []
    screenY = []
    screenHeading = []
    for x in xList:
        screenX.append(WIDTH / 2 + x*0.5)
    for y in yList:
        screenY.append(HEIGHT / 2 - y*0.5)
    for heading in headingList:
        screenHeading.append(normalize(heading-90))

    if not xIsList:
        screenX = screenX[0]
    if not yIsList:
        screenY = screenY[0]
    if not headingIsList:
        screenHeading = screenHeading[0]

    return screenX, screenY, screenHeading

def screen_to_sim(x, y, heading):
    xIsList = isinstance(x, list)
    yIsList = isinstance(y, list)
    headingIsList = isinstance(heading, list)

    xList = x if xIsList else [x]
    yList = y if yIsList else [y]
    headingList = heading if headingIsList else [heading]

    simX = []
    simY = []
    simHeading = []
    for x in xList:
        simX.append(2*(x - WIDTH / 2))
    for y in yList:
        simY.append(2*(HEIGHT / 2 - y))
    for heading in headingList:
        simHeading.append(normalize(heading+90))

    if not xIsList:
        simX = simX[0]
    if not yIsList:
        simY = simY[0]
    if not headingIsList:
        simHeading = simHeading[0]

    return simX, simY, simHeading


# Initialize pygame
pygame.init()

# Screen settings
info = pygame.display.Info()
WIDTH = info.current_w #1470
HEIGHT = info.current_h - 130 #826

screen = pygame.display.set_mode((WIDTH, HEIGHT))
print(f"screen resolution: {WIDTH}, {HEIGHT}")
pygame.display.set_caption("Brown Cube Movement")

# Colors (RGB)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BROWN = (139, 69, 19)
GREEN = (0, 255, 0)
RED = (255, 0, 0)

# mouse settings
mouseLength = 230
mouseWidth = 100
mouseCenterX = 0
mouseCenterY = 0
mouseHeading = 0
mouseSpeed = 300  # mm/s
mouseTranslationAcceleration = 0.8
mouseRotationAcceleration = 0.5

# cage settings
cageOuterLength = 421
cageOuterWidth = 480
cageInnerLength = 381
cageInnerWidth = 380
cageCenterX = 0
cageCenterY = 0
cageHeading = 0
cageLeftVelocity = 0
cageRightVelocity = 0
cageSpeed = 443  # mm/s
cageAcceleration = 0.03 #90% power when 30mm away
cageTrackWidth = 425
cagePath = []

# navigation settings
# navigation settings
stopDistance = 6
approachGain = 8.0
headingCorrectionGain = 1.9
maxWheelAcceleration = 8000

#camera settings
lastCameraUpdateTime = 0
cameraUpdatePeriod = 300 #ms
targetX = 0
targetY = 0
#added camera settings.
measuredX = measuredY = 0.0
mouseVX = mouseVY = 0.0

steeringLookahead = 0.1
steeringDeadband = 4
driveDirection = 1


def draw_scale(screen):
    # Scale position
    x = 30
    y = 800
    scale_length = 500

    # Main horizontal line
    pygame.draw.line(screen, (255, 255, 255),
                     (x, y), (x + scale_length, y), 3)

    # Vertical end markers
    pygame.draw.line(screen, (255, 255, 255),
                     (x, y - 8), (x, y + 8), 2)

    pygame.draw.line(screen, (255, 255, 255),
                     (x + scale_length, y - 8),
                     (x + scale_length, y + 8), 2)

    # Label
    font = pygame.font.SysFont(None, 24)
    label = font.render("1 meter", True, (255, 255, 255))
    screen.blit(label, (x + 200, y - 30))


def print_time(elapsed_time):
    font = pygame.font.SysFont(None, 24)
    label = font.render(f"time: {round(elapsed_time, 2)}", True, (255, 255, 255))
    screen.blit(label, (1350, 20))


def define_rect(x, y, l, w, theta):
    global mouseMinX, mouseMaxX, mouseMinY, mouseMaxY

    # Convert degrees to radians
    theta = math.radians(90 - theta)

    # Half dimensions
    a = l / 2
    b = w / 2

    # Local corner coordinates
    corners = [
        ( a,  b),
        ( a, -b),
        (-a, -b),
        (-a,  b)
    ]

    # Rotate and translate each corner
    rotatedCornerX = []
    rotatedCornerY = []

    for u, v in corners:

        px = x + u * math.cos(theta) - v * math.sin(theta)
        py = y + u * math.sin(theta) + v * math.cos(theta)


        rotatedCornerX.append(px)
        rotatedCornerY.append(py)

    mouseMinX = min(rotatedCornerX)
    mouseMaxX = max(rotatedCornerX)
    mouseMinY = min(rotatedCornerY)
    mouseMaxY = max(rotatedCornerY)

    return [rotatedCornerX, rotatedCornerY]


def draw_rect(screen, color, CornerX, CornerY):

    screenCornerX, screenCornerY, _ = sim_to_screen(CornerX, CornerY, 0)

    corners = list(zip(screenCornerX, screenCornerY))
    
    pygame.draw.polygon(screen, color, corners)


#mouse
def update_mouse(deltaTime):
    global mouseCenterY, mouseCenterX, mouseSpeed, mouseHeading, mouseTranslationAcceleration, mouseRotationAcceleration

    deltaX = 0
    deltaY = 0

    """
    #keyboard input command
    keys = pygame.key.get_pressed()
    if keys[pygame.K_UP]:
        deltaY += mouseSpeed * deltaTime
    if keys[pygame.K_DOWN]:
        deltaY -= mouseSpeed * deltaTime
    if keys[pygame.K_LEFT]:
        deltaX -= mouseSpeed * deltaTime
    if keys[pygame.K_RIGHT]:
        deltaX += mouseSpeed * deltaTime

    #calculate new pos
    mouseCenterY += deltaY
    mouseCenterX += deltaX
    """

    #cursor input command
    cursorX, cursorY = pygame.mouse.get_pos()
    cursorX, cursorY, _ = screen_to_sim(cursorX, cursorY, 0)

    #calculate new pos
    deltaX = (cursorX - mouseCenterX) * mouseTranslationAcceleration
    deltaY = (cursorY - mouseCenterY) * mouseTranslationAcceleration

    distance = math.sqrt(deltaX**2 + deltaY**2)
    if distance > mouseSpeed*deltaTime:
        scale = mouseSpeed*deltaTime / distance
        deltaX *= scale
        deltaY *= scale

    mouseCenterX += deltaX
    mouseCenterY += deltaY

    #calculate heading
    if deltaX != 0 or deltaY != 0:
        targetHeading = math.degrees(math.atan2(deltaX, deltaY))

        deltaHeading = normalize(targetHeading - mouseHeading)

        mouseHeading += deltaHeading * mouseRotationAcceleration
        mouseHeading = normalize(mouseHeading)

def constrain_mouse():
    global mouseCenterX, mouseCenterY, cageHeading

    # Convert mouse and cage headings to radians
    mouseAngle = math.radians(90 - mouseHeading)
    cageAngle = math.radians(90 - cageHeading)

    # Mouse's four local corners
    localCorners = [
        ( mouseLength / 2,  mouseWidth / 2),
        ( mouseLength / 2, -mouseWidth / 2),
        (-mouseLength / 2, -mouseWidth / 2),
        (-mouseLength / 2,  mouseWidth / 2)
    ]

    # Rotate mouse corners into simulation coordinates
    mouseCorners = []

    for u, v in localCorners:
        px = u * math.cos(mouseAngle) - v * math.sin(mouseAngle)
        py = u * math.sin(mouseAngle) + v * math.cos(mouseAngle)

        mouseCorners.append((mouseCenterX + px, mouseCenterY + py))

    # Transform corners into cage-local coordinates
    cageCorners = []

    for x, y in mouseCorners:
        dx = x - cageCenterX
        dy = y - cageCenterY

        localX = (dx * math.cos(cageAngle) + dy * math.sin(cageAngle))

        localY = (-dx * math.sin(cageAngle) + dy * math.cos(cageAngle))

        cageCorners.append((localX, localY))

    # Find mouse's boundaries in cage coordinates
    minX = min(x for x, y in cageCorners)
    maxX = max(x for x, y in cageCorners)
    minY = min(y for x, y in cageCorners)
    maxY = max(y for x, y in cageCorners)

    # Calculate corrections
    correctionX = 0
    correctionY = 0

    if minX < -cageInnerWidth / 2:
        correctionX = -cageInnerWidth / 2 - minX

    elif maxX > cageInnerWidth / 2:
        correctionX = cageInnerWidth / 2 - maxX

    if minY < -cageInnerLength / 2:
        correctionY = -cageInnerLength / 2 - minY

    elif maxY > cageInnerLength / 2:
        correctionY = cageInnerLength / 2 - maxY

    # Move the mouse back into the cage
    mouseCenterX += (correctionX * math.cos(cageAngle) - correctionY * math.sin(cageAngle))

    mouseCenterY += (correctionX * math.sin(cageAngle) + correctionY * math.cos(cageAngle))


#camera
def global_to_cage(x, y):
    difX = x - cageCenterX
    difY = y - cageCenterY

    theta = math.radians(cageHeading)

    cageX = difX * math.cos(theta) - difY * math.sin(theta)
    cageY = difX * math.sin(theta) + difY * math.cos(theta)

    return cageX, cageY

def cage_to_global(cageX, cageY):
    theta = math.radians(cageHeading)

    difX = cageX * math.cos(theta) + cageY * math.sin(theta)
    difY = -cageX * math.sin(theta) + cageY * math.cos(theta)

    globalX = cageCenterX + difX
    globalY = cageCenterY + difY

    return globalX, globalY


def draw_cage_path():
    global cagePath

    for path in cagePath:
        x = path[0]
        y = path[1]
        screenX, screenY, _ = sim_to_screen(x, y, 0)
        pygame.draw.circle(screen, RED, (round(screenX), round(screenY)), 3, width=0)

''' def update_camera(currentTime, mouseCornerX, mouseCornerY):
    global lastCameraUpdateTime, cameraUpdatePeriod
    global mouseCenterX, mouseCenterY, targetX, targetY

    #check it its update time yet
    if (currentTime - lastCameraUpdateTime) < cameraUpdatePeriod:
        return
    lastCameraUpdateTime = currentTime

    #find mouse position relative to cage
    cornersX = []
    cornersY = []
    for x,y in zip(mouseCornerX, mouseCornerY):
        mouseX, mouseY = global_to_cage(x, y)
        cornersX.append(mouseX)
        cornersY.append(mouseY)
    centerX, centerY = global_to_cage(mouseCenterX, mouseCenterY)

    #calculate target pos
    maxX = max(cornersX)
    minX = min(cornersX)
    maxY = max(cornersY)
    minY = min(cornersY)
    profileX = abs(maxX - minX)
    profileY = abs(maxY - minY)
    # targetX = centerX * profileX/profileY
    # targetY = centerY * profileY/profileX
    targetX, targetY = cage_to_global(centerX, centerY)
    print(targetX, targetY) '''

def update_camera(currentTime, mouseCornerX, mouseCornerY):
    global lastCameraUpdateTime
    global measuredX, measuredY
    global mouseVX, mouseVY
    global targetX, targetY

    first = lastCameraUpdateTime is 
    
    ageMs = 0 if first else currentTime - lastCameraUpdateTime

    if first or ageMs >= 300:

        x = sum(mouseCornerX) / len(mouseCornerX)
        y = sum(mouseCornerY) / len(mouseCornerY)

        if not first:
            
            dt = ageMs / 1000

            mouseVX = (x - measuredX) / dt
            mouseVY = (y - measuredY) / dt

        measuredX = x
        measuredY = y

        lastCameraUpdateTime = currentTime
        ageMs = 0
        
    t = ageMs / 1000

    targetX = measuredX + mouseVX * t
    targetY = measuredY + mouseVY * t


#cage
def update_cage(deltaTime):
    global cageLeftVelocity, cageRightVelocity, cageTrackWidth
    global cageCenterX, cageCenterY, cageHeading

    distLeft = cageLeftVelocity * deltaTime
    distRight = cageRightVelocity * deltaTime

    distTranslation = (distLeft + distRight)/2
    distAngular = math.degrees((distLeft - distRight)/cageTrackWidth)

    cageCenterX += math.sin(math.radians(cageHeading)) * distTranslation
    cageCenterY += math.cos(math.radians(cageHeading)) * distTranslation
    cageHeading = normalize(cageHeading + distAngular)

def navigate_cage(deltaTime):
    global cageLeftVelocity, cageRightVelocity

    if deltaTime <= 0:
        return

    # ==========================================
    # 1. TARGET POSITION
    # ==========================================

    difX = targetX - cageCenterX
    difY = targetY - cageCenterY

    dist = math.hypot(difX, difY)

    # ==========================================
    # 2. HEADING ERROR
    # ==========================================

    targetBearing = math.atan2(difX, difY)
    currentHeading = math.radians(cageHeading)

    error = math.atan2(
        math.sin(targetBearing - currentHeading),
        math.cos(targetBearing - currentHeading)
    )

    errorDegrees = math.degrees(error)

    # ==========================================
    # 3. DESIRED WHEEL VELOCITIES
    # ==========================================

    if dist <= stopDistance:

        desiredLeft = 0.0
        desiredRight = 0.0

    else:

        # Desired speed magnitude
        desiredSpeed = min(
            approachGain * dist,
            cageSpeed
        )

        # Brake as the target approaches
        brakingSpeed = math.sqrt(
            2 * maxWheelAcceleration *
            max(0.0, dist - stopDistance)
        )

        desiredSpeed = min(
            desiredSpeed,
            brakingSpeed
        )

        # Signed linear velocity:
        # Positive = forward
        # Negative = backward
        linearVelocity = desiredSpeed * math.cos(error)

        # Angular velocity:
        # Positive = clockwise
        # Negative = counterclockwise
        angularVelocity = (
            linearVelocity / dist
            + headingCorrectionGain
        ) * math.sin(error)

        # ======================================
        # 4. DIFFERENTIAL DRIVE
        # ======================================

        desiredLeft = (
            linearVelocity
            + angularVelocity * cageTrackWidth / 2
        )

        desiredRight = (
            linearVelocity
            - angularVelocity * cageTrackWidth / 2
        )

        # Preserve wheel-speed ratio
        maxWheelSpeed = max(
            abs(desiredLeft),
            abs(desiredRight)
        )

        if maxWheelSpeed > cageSpeed:

            scale = cageSpeed / maxWheelSpeed

            desiredLeft *= scale
            desiredRight *= scale

    # ==========================================
    # 5. ACCELERATION LIMITING
    # ==========================================

    maxChange = maxWheelAcceleration * deltaTime

    cageLeftVelocity += constrain(
        desiredLeft - cageLeftVelocity,
        -maxChange,
        maxChange
    )

    cageRightVelocity += constrain(
        desiredRight - cageRightVelocity,
        -maxChange,
        maxChange
    )

    # ==========================================
    # 6. DEBUG OUTPUT
    # ==========================================

    print(
        f"Distance: {dist:.1f} mm | "
        f"Error: {errorDegrees:.1f}° | "
        f"Linear: {linearVelocity if dist > stopDistance else 0:.1f} | "
        f"Left: {cageLeftVelocity:.1f} | "
        f"Right: {cageRightVelocity:.1f}"
    )

# Main game loop
time.sleep(1)
clock = pygame.time.Clock()
startTime = pygame.time.get_ticks()
running = True

while running:

    #check time
    deltaTime = clock.tick(100) / 1000
    currentTime = pygame.time.get_ticks()
    runTime = (currentTime - startTime) / 1000

    # Check for events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Draw background
    screen.fill(BLACK)

    #simulate mouse movement
    update_mouse(deltaTime)
    constrain_mouse()
    # mouseCenterX = 100
    # mouseCenterY = 50

    #draw mouse
    mouseCornerX, mouseCornerY = define_rect(mouseCenterX, mouseCenterY, mouseLength, mouseWidth, mouseHeading)

    #simulate cage movement
    update_cage(deltaTime)
    cagePath.append((cageCenterX, cageCenterY))
    navigate_cage(deltaTime)
    print(f"time: {runTime:.1f}")
    update_camera(currentTime, mouseCornerX, mouseCornerY)

    #draw cage
    cageOuterCornerX, cageOuterCornerY = define_rect(cageCenterX, cageCenterY, cageOuterLength, cageOuterWidth, cageHeading)
    draw_rect(screen, GREEN, cageOuterCornerX, cageOuterCornerY)
    cageInnerCornerX, cageInnerCornerY = define_rect(cageCenterX, cageCenterY, cageInnerLength, cageInnerWidth, cageHeading)
    draw_rect(screen, BLACK, cageInnerCornerX, cageInnerCornerY)

    #draw mouse
    draw_rect(screen, BROWN, mouseCornerX, mouseCornerY)

    #draw path
    draw_cage_path()

    #draw graphic scale of 1m
    draw_scale(screen)

    #print timer
    print_time(runTime)

    # Update display
    pygame.display.flip()

# Quit pygame
pygame.quit()
sys.exit()
