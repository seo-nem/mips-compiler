.data
v_a: .word 0
v_b: .word 0
v_t: .word 0
v_x: .word 0
.text
.globl main
main:
    li $t0, 7
    sw $t0, v_x
    lw $t1, v_x
    move $a0, $t1
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall
