#Note: This is a very crude and rushed prototype of 2D balloon physics. 
#Apologises for no optimization and a lack of consistent "clean code" practices. 

import cv2 as cv2
import numpy as np
import os
import math


SCR_WIDTH  = 1200
SCR_HEIGHT = 800
channels = 3

size = (SCR_HEIGHT,SCR_WIDTH,channels)

window_name = "Balloon Physics"

class Vector2D:
    def __init__(self, x =0, y =0):
        self.x = x
        self.y = y

    def __add__(self, b):
        return Vector2D(self.x + b.x, self.y + b.y)

    def __sub__(self, b):
        return Vector2D(self.x - b.x, self.y - b.y)
    
    def Dot(self,b):
        return self.x*b.x + self.y*b.y

    def Cross(self,b):
        return self.x*b.y - self.y*b.x

    def Coords(self):
        return [self.x, self.y]

    def CoordsInt(self):
        return [int(self.x), int(self.y)]

    def Length(self):
        return math.sqrt(math.pow(self.x,2)+math.pow(self.y,2))
    
    def Normalized(self):
        return Vector2D(self.x/self.Length(),self.y/self.Length())
    
    def Scaled(self, scale):
        return Vector2D(self.x *scale, self.y *scale)

class Point:
    def __init__(self, px = 0, py = 0):
        self.pos = Vector2D(px, py)
        self.v = Vector2D(0,0)

    def Move(self):
        self.pos = self.pos + self.v

    def Damp(self,df = 0.975):
        self.v = self.v.Scaled(df)

    def Draw(self, image, color = (0,0,255)):
        cv2.circle(image,self.pos.CoordsInt(),10, color,-1)

class Link:
    def __init__(self, p0:Point, p1:Point):
        self.p0 = p0
        self.p1 = p1
        self.normal = Vector2D(0,0)
        self.rc = 0.005

    def ComputeNormal(self):
        dir = self.p1.pos - self.p0.pos 

        self.normal = Vector2D(math.cos(-math.pi/2)*dir.x - math.sin(-math.pi/2)*dir.y,math.sin(-math.pi/2)*dir.x + math.cos(-math.pi/2)*dir.y)
        

        length = self.normal.Length()

        self.normal.x/=length
        self.normal.y/=length


    def ApplyForce(self):
        dist = self.p1.pos - self.p0.pos; 
        length = dist.Length()
        force = dist.Scaled(self.rc)

        self.p0.v = self.p0.v + force
        self.p1.v = self.p1.v - force
        
    def ApplyPressure(self, pressure = 1):
        force = self.normal.Normalized().Scaled(pressure)
        self.p0.v = self.p0.v + force
        self.p1.v = self.p1.v + force


    def DrawNormal(self, image):
        scale = 70
        ps = Vector2D((self.p0.pos.x+self.p1.pos.x)/2, (self.p0.pos.y+self.p1.pos.y)/2)
        pe = Vector2D(ps.x+self.normal.x * scale, ps.y+self.normal.y * scale)
        cv2.line(image,ps.CoordsInt(), pe.CoordsInt(), (0,0,255), 2)



    def Draw(self, image):
        cv2.line(image, self.p0.pos.CoordsInt(),self.p1.pos.CoordsInt(), (255,255,255), 2)

class MoveableCircle:
    def __init__(self):
        self.r = 80
        self.pos = Vector2D(int(SCR_WIDTH/2),int(SCR_HEIGHT/2))

    def Draw(self, image):
        cv2.circle(image,self.pos.CoordsInt(),self.r, (0,255,0),2)

class Balloon:
    def __init__(self):
        self.pointList = []
        self.linkList = []
        

    def CreateLinks(self):
        self.linkList = []
        for i in range(len(self.pointList)-1):
            self.linkList.append(Link(self.pointList[i],self.pointList[i+1]))
        self.linkList.append(Link(self.pointList[len(self.pointList)-1],self.pointList[0]))


    def PushFromCircle(self, circle: MoveableCircle):
        for p in self.pointList:
            dist = p.pos-circle.pos
            length = dist.Length()
            if length<circle.r:
                dNorm = dist.Normalized().Scaled(-1)
                dot = p.v.Dot(dNorm)
                if(dot>0):
                    p.v -= dNorm.Scaled(dot) 


                p.pos = circle.pos+dist.Normalized().Scaled(circle.r)


    def PushFromWalls(self):
        for p in self.pointList:
            if p.pos.x < 0:
                p.pos.x = 0
                if(p.v.x<0):
                    p.v.x=0
            if p.pos.x >= SCR_WIDTH:
                p.pos.x = SCR_WIDTH-1
                if(p.v.x>0):
                    p.v.x=0

            if p.pos.y < 0:
                p.pos.y = 0
                if(p.v.y<0):
                    p.v.y=0

            if p.pos.y >= SCR_HEIGHT:
                p.pos.y = SCR_HEIGHT-1
                if(p.v.y>0):
                    p.v.y=0

    def ApplyLinkForce(self):
        for l in self.linkList:
            l.ApplyForce()

    def ApplyPressure(self, pressure = 1):
        for l in self.linkList:
            l.ApplyPressure(pressure)


    def ApplyForce(self, f):
        for p in self.pointList:
            p.v.y -=  f

    def MovePoints(self):
        for p in self.pointList:
            p.Move()

    def Damp(self, df = 0.991):
        for p in self.pointList:
            p.Damp(df)

    def ComputeNormals(self):
        for l in self.linkList:
            l.ComputeNormal()

    def DrawPoints(self, image):
        for p in self.pointList:
            p.Draw(image)

    def DrawPoint(self, image, i):
            self.pointList[i].Draw(image,(255,0,0))


    def DrawLinks(self, image):
        for l in self.linkList:
            l.Draw(image)

    def DrawNormals(self, image):
        for l in self.linkList:
            l.DrawNormal(image)


    def GetVertexList(self):
        vList=[]

        for p in self.pointList:
            vList.append(p.pos)

        return vList

def ComputeTriArea(v0:Vector2D, v1:Vector2D, v2:Vector2D):
    e0 = v1-v0
    e1 = v2-v0

    e1Norm = e1.Normalized()

    dot = e0.Dot(e1Norm)
    h = (e0-e1Norm.Scaled(dot)).Length()
    l = e1.Length()
    return (l*h)/2




def IsEar(vList, i):

    iList =[]

    iList.append(i)
    if (i-1<0):
        iList.append(len(vList)-1)
    else:
        iList.append(i-1)
    iList.append((i+1) % (len(vList)))

    vec0 = vList[iList[0]]-vList[iList[1]]
    vec1 = vList[iList[0]]-vList[iList[2]]

    epsilon = 1

    if(vec0.Cross(vec1)<0):
        triArea = ComputeTriArea(vList[iList[0]],vList[iList[1]],vList[iList[2]])
        for j in range (len(vList)):
            if j not in (iList):
                area1 = ComputeTriArea(vList[j],vList[iList[0]],vList[iList[1]])
                area2 = ComputeTriArea(vList[j],vList[iList[1]],vList[iList[2]])
                area3 = ComputeTriArea(vList[j],vList[iList[2]],vList[iList[0]])
                totalArea = area1 + area2 + area3
                if (totalArea) <=triArea + epsilon:
                    return False
        return True
    else :
        return False

def TriangulatePolygon(vList, oldMesh):
    vListLocal = vList[:]
    vResult = []
    stuck = False
    while len(vListLocal)>3:

        # A hopefully temporary workaround. This is extremely rare, but if due to rounding errors 
        # no suitable ear can be found just use the old mesh from the previous time step. 
        # This works fine since the mesh changes very little from one time step to another. 
        # After position update the problematic vertex positioning is no longer present. 
        if stuck:
            return oldMesh
        stuck = True
        for i in range (len(vListLocal)):
            #check if it's a ear
            if IsEar(vListLocal, i):
                vResult.append(vListLocal[i-1])
                vResult.append(vListLocal[i])
                vResult.append(vListLocal[(i+1)%len(vListLocal)])

                vListLocal.pop(i)
                stuck = False
                break

    return vResult

def DrawTriangles(vList, image):
        for i in range (0,len(vList),3):
            cv2.line(image, vList[i].CoordsInt(),vList[i+1].CoordsInt(), (255,255,255), 2)
            cv2.line(image, vList[i+1].CoordsInt(),vList[i+2].CoordsInt(), (255,255,255), 2)
            cv2.line(image, vList[i+2].CoordsInt(),vList[i].CoordsInt(), (255,255,255), 2)

def ComputeMeshArea(vList):
    totalArea = 1
    for i in range (0,len(vList),3):
        totalArea+=ComputeTriArea(vList[i],vList[i+1],vList[i+2])

    return totalArea


def DrawPixel(image, color):
    image[int(SCR_HEIGHT/2)][int(SCR_WIDTH/2)][2]=color


def GetMousePos(event, x,y, flags, param:Balloon):
    #print("x : ",x, "y: ", y)
    #print("param:", param)
    if event == cv2.EVENT_LBUTTONDOWN:
        param.pointList.append(Point(x,y))


mvCircle =MoveableCircle()

balloon = Balloon()

image = np.zeros(size, np.uint8)
cv2.imshow(window_name, image)
cv2.setMouseCallback(window_name,GetMousePos,balloon)




drawPoints = True
ApplyForce = False


pressure = 0.01
balloonAreaStart = 1
balloonAreaCurr = 1


triangulated = []

while (True):
    image = np.zeros(size, np.uint8)
    
   

    for i in range(8):
        vList = balloon.GetVertexList()

        #This operation is too costly for this non-optimized code so it's performed sparingly. 
        #Since, the mesh and area change only slightly from one times step to another it works fine.
        if i == 0:
            triangulated = TriangulatePolygon(vList,triangulated)
            balloonAreaCurr = ComputeMeshArea(triangulated)
        balloon.PushFromCircle(mvCircle)
        balloon.PushFromWalls()
        balloon.ComputeNormals()
        balloon.ApplyLinkForce()
        balloon.ApplyPressure(pressure*(balloonAreaStart/balloonAreaCurr))
        if ApplyForce:
            balloon.ApplyForce(0.003)
        balloon.MovePoints()
        balloon.Damp(0.990)

    
    balloon.DrawLinks(image)

    if drawPoints:
        balloon.DrawPoints(image)
        balloon.DrawNormals(image)

    mvCircle.Draw(image)

    cv2.imshow(window_name, image)
    key = cv2.waitKey(1)


    if (key == ord('x')):
        os._exit(1)
    if (key == ord('p')):

        if(len(balloon.pointList)<20):
            print("Too few points: need at least 20!")
        else:
            balloon.CreateLinks()
            balloonAreaStart = ComputeMeshArea(triangulated)
            balloonAreaCurr = balloonAreaStart
            cv2.setMouseCallback(window_name, lambda *args : None)
            drawPoints = False

    if (key == ord('w')):
        mvCircle.pos.y-=8
    if (key == ord('s')):
        mvCircle.pos.y+=8
    if (key == ord('a')):
        mvCircle.pos.x-=8
    if (key == ord('d')):
        mvCircle.pos.x+=8

    if (key == ord('n')):
        drawPoints = False
    if (key == ord('m')):
        drawPoints = True
       

    if (key == ord('k')):
        pressure-=0.002
        print("pressure:", pressure)
    if (key == ord('l')):
        pressure+=0.002
        print("pressure:", pressure)


    if (key == ord('9')):
        ApplyForce = False
    if (key == ord('0')):
        ApplyForce = True

   
