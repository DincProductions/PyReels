#version 330 core
in vec3 normal;
in float depth;
uniform float id;
layout(location=0) out vec4 nd;
layout(location=1) out float mask;
void main(){ nd=vec4(normalize(normal),depth);mask=id; }