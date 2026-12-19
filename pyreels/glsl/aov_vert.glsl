#version 330 core
in vec3 pos,nor;
uniform mat4 vp,view,model;
out vec3 normal;
out float depth;
void main(){
    vec4 w=model*vec4(pos,1);
    gl_Position=vp*w;
    normal=transpose(inverse(mat3(model)))*nor;
    depth=-(view*w).z;
}